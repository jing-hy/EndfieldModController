# SPDX-License-Identifier: AGPL-3.0-only
"""本地回环 HTTP RPC 服务：供 Tauri/Rust 壳在无 pywebview 窗口模式下调用后端 API。

只使用标准库（`http.server.ThreadingHTTPServer` / `json` / `secrets`），零新增依赖：
- 仅监听 `127.0.0.1` 随机端口 `0`；
- 每次启动生成随机 Bearer Token，未携带或校验失败一律返回 401；
- 只允许调用 `api` 上非 `_` 开头的公开可调用方法；
- 监听 `stdin` 直到 EOF（父进程崩溃/被强杀时立即触发优雅退出，防止僵尸进程占锁）。
"""
from __future__ import annotations

import hmac
import json
import os
import secrets
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAX_BODY_BYTES = 64 * 1024 * 1024  # 64 MB（兼容分块导入等大载荷）
MAX_CONCURRENT_REQUESTS = 16
KEEPALIVE_TIMEOUT_SECONDS = 30.0


def _collect_allowed_methods(api: Any) -> frozenset[str]:
    """收集 API 类层级上的公开方法名作为显式 RPC 白名单（排除属性与 object 方法）。"""
    allowed: set[str] = set()
    for cls in type(api).__mro__:
        if cls is object:
            continue
        for name, attr in vars(cls).items():
            if name.startswith("_"):
                continue
            if callable(attr) and not isinstance(attr, property):
                allowed.add(name)
    # 兼容测试中把函数直接挂在实例 __dict__ 上的轻量替身
    for name, val in getattr(api, "__dict__", {}).items():
        if not name.startswith("_") and callable(val):
            allowed.add(name)
    return frozenset(allowed)


class BridgeServer:
    """受管本地回环 RPC 服务实例。"""

    def __init__(
        self,
        api: Any,
        *,
        token: str | None = None,
        host: str = "127.0.0.1",
        port: int = 0,
        allowed_methods: frozenset[str] | set[str] | None = None,
        max_concurrent: int = MAX_CONCURRENT_REQUESTS,
    ) -> None:
        self._api = api
        self._token = token or secrets.token_urlsafe(32)
        self._allowed_methods = (
            frozenset(allowed_methods)
            if allowed_methods is not None
            else _collect_allowed_methods(api)
        )
        self._semaphore = threading.BoundedSemaphore(max(1, int(max_concurrent)))
        self._shutdown_event = threading.Event()
        self._server = ThreadingHTTPServer((host, port), self._make_handler())
        self._server.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def token(self) -> str:
        return self._token

    @property
    def shutdown_event(self) -> threading.Event:
        return self._shutdown_event

    def handshake_payload(self) -> dict[str, Any]:
        """输出给父进程（Tauri 壳）的握手信息。"""
        return {
            "ready": True,
            "host": "127.0.0.1",
            "port": self.port,
            "token": self._token,
            "pid": os.getpid(),
        }

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._server.serve_forever, name="emc-bridge-http", daemon=True)
        self._thread.start()

    def request_shutdown(self) -> None:
        self._shutdown_event.set()

    def stop(self) -> None:
        self._shutdown_event.set()
        try:
            self._server.shutdown()
        except Exception:  # noqa: BLE001
            pass
        try:
            self._server.server_close()
        except Exception:  # noqa: BLE001
            pass

    def _authorized(self, header: str | None) -> bool:
        if not header:
            return False
        prefix = "Bearer "
        if not header.startswith(prefix):
            return False
        candidate = header[len(prefix):].strip()
        return hmac.compare_digest(candidate, self._token)

    def _make_handler(self) -> type[BaseHTTPRequestHandler]:
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = KEEPALIVE_TIMEOUT_SECONDS

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                # 不污染 stdout（stdout 留给父进程读握手 JSON）。
                return

            def _should_keep_alive(self) -> bool:
                conn = str(self.headers.get("Connection") or "").lower()
                if "close" in conn:
                    return False
                if self.request_version == "HTTP/1.1":
                    return True
                return "keep-alive" in conn

            def _send_json(self, status: int, payload: dict[str, Any], *, force_close: bool = False) -> None:
                body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
                keep_alive = (not force_close) and self._should_keep_alive()
                self.close_connection = not keep_alive
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "keep-alive" if keep_alive else "close")
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()

            def _read_json_body(self) -> dict[str, Any] | None:
                raw_len = self.headers.get("Content-Length")
                try:
                    length = int(raw_len) if raw_len else 0
                except ValueError:
                    return None
                if length < 0 or length > MAX_BODY_BYTES:
                    return None
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:  # noqa: BLE001
                    return None
                return data if isinstance(data, dict) else None

            def do_GET(self) -> None:  # noqa: N802
                if self.path == "/health":
                    self._send_json(200, {"ok": True, "pid": os.getpid()})
                    return
                self._send_json(404, {"ok": False, "error": "not_found"})

            def do_POST(self) -> None:  # noqa: N802
                if not bridge._authorized(self.headers.get("Authorization")):
                    self._send_json(401, {"ok": False, "error": "unauthorized"}, force_close=True)
                    return

                if self.path == "/shutdown":
                    self._send_json(200, {"ok": True}, force_close=True)
                    bridge.request_shutdown()
                    return

                if self.path != "/invoke":
                    self._send_json(404, {"ok": False, "error": "not_found"})
                    return

                payload = self._read_json_body()
                if payload is None:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, force_close=True)
                    return

                method = payload.get("method")
                args = payload.get("args", [])
                if not isinstance(method, str) or not method or method.startswith("_"):
                    self._send_json(400, {"ok": False, "error": "invalid_method"})
                    return
                fn = getattr(bridge._api, method, None)
                if not callable(fn):
                    self._send_json(404, {"ok": False, "error": f"method_not_found: {method}"})
                    return
                if method not in bridge._allowed_methods:
                    self._send_json(403, {"ok": False, "error": f"method_not_allowed: {method}"})
                    return
                if not isinstance(args, list):
                    self._send_json(400, {"ok": False, "error": "invalid_args"})
                    return

                acquired = bridge._semaphore.acquire(timeout=5.0)
                if not acquired:
                    self._send_json(503, {"ok": False, "error": "server_busy"})
                    return
                try:
                    result = fn(*args)
                except Exception as exc:  # noqa: BLE001
                    tb = traceback.format_exc()
                    # 完整堆栈只进 stderr/日志，不回传前端
                    try:
                        sys.stderr.write(f"[bridge] {method} raised {type(exc).__name__}: {exc}\n{tb}\n")
                        sys.stderr.flush()
                    except Exception:  # noqa: BLE001
                        pass
                    self._send_json(
                        500,
                        {"ok": False, "error": str(exc), "type": type(exc).__name__},
                    )
                    return
                finally:
                    bridge._semaphore.release()

                self._send_json(200, {"ok": True, "result": result})

        return Handler


def watch_parent_stdin(shutdown_event: threading.Event) -> None:
    """监听父进程 stdin 管道：EOF 即认为父进程已退出，触发优雅关停。"""

    def _watch() -> None:
        stream = getattr(sys, "stdin", None)
        if stream is None:
            return
        try:
            while not shutdown_event.is_set():
                chunk = stream.read(1)
                if not chunk:
                    shutdown_event.set()
                    return
        except Exception:  # noqa: BLE001
            shutdown_event.set()

    threading.Thread(target=_watch, name="emc-bridge-stdin", daemon=True).start()


def serve_until_shutdown(api: Any, *, watch_stdin: bool = True) -> int:
    """启动本地 Bridge 服务、输出单行握手 JSON 并阻塞至退出信号。"""
    bridge = BridgeServer(api)
    bridge.start()
    if watch_stdin:
        watch_parent_stdin(bridge.shutdown_event)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    sys.stdout.write(json.dumps(bridge.handshake_payload(), ensure_ascii=False) + "\n")
    sys.stdout.flush()

    try:
        bridge.shutdown_event.wait()
    except KeyboardInterrupt:
        pass
    finally:
        bridge.stop()
    return 0
