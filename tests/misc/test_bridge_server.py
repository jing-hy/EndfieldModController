# SPDX-License-Identifier: AGPL-3.0-only
"""本地回环 Bridge 服务测试（握手 / 鉴权 / 分发 / 私有方法拦截 / 关停）。"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from endfieldmodcontroller.shell.bridge_server import BridgeServer


class _FakeApi:
    def add(self, a: int, b: int) -> int:
        return a + b

    def boom(self) -> None:
        raise RuntimeError("boom error")

    def _secret(self) -> str:
        return "nope"


def _post(url: str, payload: dict, token: str | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_bridge_server_lifecycle_and_auth() -> None:
    server = BridgeServer(_FakeApi())
    server.start()
    base = f"http://127.0.0.1:{server.port}"
    try:
        # 1. health 免鉴权
        with urllib.request.urlopen(f"{base}/health", timeout=5) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["ok"] is True

        # 2. invoke 无 token / 错 token 拒绝
        code, body = _post(f"{base}/invoke", {"method": "add", "args": [1, 2]})
        assert code == 401 and body["error"] == "unauthorized"

        code, body = _post(f"{base}/invoke", {"method": "add", "args": [1, 2]}, token="wrong")
        assert code == 401 and body["error"] == "unauthorized"

        # 3. 正常调用
        code, body = _post(f"{base}/invoke", {"method": "add", "args": [2, 3]}, token=server.token)
        assert code == 200 and body == {"ok": True, "result": 5}

        # 4. 禁止私有方法
        code, body = _post(f"{base}/invoke", {"method": "_secret", "args": []}, token=server.token)
        assert code == 400 and body["error"] == "invalid_method"

        # 5. 不存在的方法
        code, body = _post(f"{base}/invoke", {"method": "missing", "args": []}, token=server.token)
        assert code == 404

        # 6. 业务异常透传
        code, body = _post(f"{base}/invoke", {"method": "boom", "args": []}, token=server.token)
        assert code == 500 and body["ok"] is False and "boom error" in body["error"]

        # 7. shutdown 触发退出事件
        code, body = _post(f"{base}/shutdown", {}, token=server.token)
        assert code == 200 and body["ok"] is True
        assert server.shutdown_event.wait(timeout=2)
    finally:
        server.stop()
