# SPDX-License-Identifier: AGPL-3.0-only
"""图片的"怎么动手"：本地只读服务、每线程长连接、全局并发闸门。

用户 2026-10-07 原话：「缩略图还是模糊而且**速度太慢**」。根因是每张图都得 base64 成
data URI、经 pywebview 的桥**一张张**传（一页 24 张 ≈ 3 MB 字符串注入 + 24 次跨语言往返），
为了压体积还只能把图缩到 220px，显示在 320px 的框里就是放大的糊图。
改成让 WebView2 **按 URL 自己取图**后：并发、磁盘缓存、解码都归浏览器管，
后端只负责把文件放好 —— 又快又清晰（用的就是站点原图）。

本模块不决定"要不要下、下几张、要不要后台跑"（那在 `usecases/store/images.py`），
只提供三个原语：本地服务、取图（连接复用）、批量取图（线程池 + 全局闸门）。
"""
from __future__ import annotations

import os
import posixpath
import re
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from ..messages import msg
from . import paths
from .constants import IMAGE_CONCURRENCY
from .http import user_agent

def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        try:
            log(message)
        except Exception:  # noqa: BLE001 —— 日志函数不该影响主流程
            pass


class ThumbServer:
    """本地**只读**图片服务：只服务 `runtime/cache/modstore/thumbs`，绑 `127.0.0.1` + 随机端口。

    护栏：只绑回环地址、只读、只认"哈希.jpg"这种文件名（`../` 一律挡掉）、
    daemon 线程随进程退出；**起不来就返回 0**，调用方回退到 data URI 老路。
    """

    def __init__(self) -> None:
        self._httpd: Any = None
        self._thread: threading.Thread | None = None
        self._port = 0
        self._lock = threading.Lock()

    @property
    def port(self) -> int:
        return self._port

    def ensure(self, root: Any) -> int:
        """起服务（幂等）；返回端口；失败返回 0。

        ⚠️ **同一个服务也负责角色头像**（2026-10-07 加"角色墙"布局时）：头像在
        `<root 的兄弟目录>/characters/` 下。因为 `_SERVER` 是**进程内单例、只起一次**，
        不能靠"调用方各传各的目录"—— 那样先调用的那个会把目录固化下来，后调用的就 404。
        所以这里**从 root 自己推算**出头像目录，签名保持不变。
        """
        with self._lock:
            if self._httpd is not None:
                return self._port
            try:
                import http.server

                root.mkdir(parents=True, exist_ok=True)
                # 头像目录 = `<cache>/characters`，**必须与 `character_avatars.avatar_dir()` 完全一致**。
                # ⚠️ 这两处曾经一个在 `cache/characters`、一个在 `cache/modstore/characters`
                #    （2026-10-07 实测踩到）：文件明明下好了、服务却一律 404，
                #    排查时最费时间的就是这种"两边都对、就是不在同一个地方"。
                avatars = root.parent.parent / "characters"
                avatars.mkdir(parents=True, exist_ok=True)
                # 头像**不随包**（2026-11-28）：改由 `character_avatars` 从官网拉到
                # `<cache>/characters/`，所以这里只服务这一个目录。

                class _Handler(http.server.SimpleHTTPRequestHandler):
                    def __init__(self, *args: Any, **kwargs: Any) -> None:
                        super().__init__(*args, directory=str(root), **kwargs)

                    def log_message(self, *args: Any) -> None:   # 本项目没有控制台，别刷日志
                        return

                    def end_headers(self) -> None:
                        # 显式给缓存头：WebView2 对"没有 Cache-Control"的响应会用启发式缓存，
                        # 切页回来可能重新请求 —— 这些图按 URL 命名、内容不变，直接长缓存。
                        self.send_header("Cache-Control", "public, max-age=86400")
                        super().end_headers()

                    def translate_path(self, path: str) -> str:
                        name = posixpath.basename(urllib.parse.urlsplit(path).path)
                        # ① 商城缩略图：`<16 位 hex>.jpg`
                        if re.fullmatch(r"[0-9a-f]{16}\.jpg", name):
                            return str(root / name)
                        # ② 角色头像：`<名字>[.<构建 hash>].png|jpg`（白名单与
                        #    `character_avatars._NAME_RE` 保持一致，两边都挡 `../`）
                        if re.fullmatch(r"[a-z0-9_]+(?:\.[0-9a-f]{6,})?\.(?:png|jpg|jpeg|webp)",
                                        name, re.I):
                            return str(avatars / name)      # 没下好 ⇒ 404，符合预期
                        return str(root / "__forbidden__")

                self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
                self._port = int(self._httpd.server_address[1])
                self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True,
                                                name="mc-thumbs")
                self._thread.start()
            except Exception:  # noqa: BLE001 —— 起不来就走降级，绝不让商城打不开
                self._httpd = None
                self._port = 0
            return self._port


_SERVER = ThumbServer()

#: 每线程一条到图片 CDN 的**长连接**（见 `image_get`）。
_IMAGE_LOCAL = threading.local()


def image_get(url: str, *, timeout: int = 12, attempts: int = 2) -> bytes:
    """取一张图 —— **复用连接并接入代理配置**。

    ⚠️ 2026-10-07 实测：图片慢的主因是每张图都重建 TCP+TLS（新建连接首张 TTFB 2.58s，
    复用后 0.28~0.55s）。这里按 `(host, proxy)` 维护每线程一条长连接。
    连接被对端掐掉时快速丢掉重来一次；如果是静默超时则不再等满第二轮，避免拖饿并发槽位。
    """
    import http.client

    from .. import fastnet

    parts = urllib.parse.urlsplit(url)
    host = parts.netloc
    port = parts.port or 443
    hostname = parts.hostname or host
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    proxy = str(fastnet.get_proxy() or "").strip()
    pool_key = f"{host}|{proxy}"
    pool: dict[str, Any] = getattr(_IMAGE_LOCAL, "pool", None)
    if pool is None:
        pool = {}
        _IMAGE_LOCAL.pool = pool

    last: Exception | None = None
    for attempt in range(max(1, attempts)):
        conn = pool.get(pool_key)
        reused = conn is not None
        try:
            if conn is None:
                if proxy:
                    p = urllib.parse.urlsplit(proxy if "://" in proxy else f"http://{proxy}")
                    phost = p.hostname or ""
                    pport = p.port or 80
                    conn = http.client.HTTPSConnection(phost, pport, timeout=timeout)
                    conn.set_tunnel(hostname, port)
                else:
                    conn = http.client.HTTPSConnection(host, timeout=timeout)
                pool[pool_key] = conn
            conn.request("GET", path,
                         headers={"User-Agent": user_agent(), "Accept": "image/*"})
            response = conn.getresponse()
            blob = response.read()
            if response.status != 200:
                raise OSError(f"HTTP {response.status}")
            if not blob:
                raise OSError(msg("store.image_empty_response"))
            return blob
        except TimeoutError as exc:
            last = exc
            try:
                if conn is not None:
                    conn.close()
            except Exception:  # noqa: BLE001
                pass
            pool.pop(pool_key, None)
            if not reused:
                break
        except Exception as exc:  # noqa: BLE001 —— 连接坏了（对端关闭）就丢掉重来
            last = exc
            try:
                if conn is not None:
                    conn.close()
            except Exception:  # noqa: BLE001
                pass
            pool.pop(pool_key, None)
            if attempt >= attempts - 1:
                break
    raise OSError(msg("store.image_fetch_failed", last=last))


#: **全局**同时连图片 CDN 的上限 —— 所有批次共用这一道闸门（见 `constants.IMAGE_CONCURRENCY`）。
_IMAGE_SLOTS = threading.BoundedSemaphore(IMAGE_CONCURRENCY)


def fetch_image(config: Any, url: str, timeout: int,
                log: Callable[[str], None] | None) -> bool:
    """取一张图并落到本地缓存；返回是否成功。

    ⚠️ 两点都是实测定下来的：
    ① **不要走 `fastnet`**（`dependencies._http_get`）—— 那是给几十 MB 安装包准备的
       线路预检/分块决策，套在小图上代价极高；
    ② **必须复用连接** —— 新建连接光 TLS 握手就要 1.4 秒，而同一条连接上的后续图
       只要 0.3~0.5 秒（见 `image_get`）。

    失败**不留半张图**（`.part` 与目标一起清掉），也不重试 —— 一张失败不该拖住整页。
    """
    path = paths.thumb_path(config, url)
    tmp = path.with_name(path.name + ".part")
    try:
        # 全局并发闸门（见 constants.IMAGE_CONCURRENCY）：多批次叠加时在这里排队，
        # 而不是一起去撞服务端的同 IP 并发限制。排队时间不计入单张超时。
        with _IMAGE_SLOTS:
            blob = image_get(url, timeout=timeout)
        tmp.write_bytes(blob)
        os.replace(tmp, path)          # 原子落位
        return True
    except Exception as exc:  # noqa: BLE001 —— 一张图失败不影响整页
        for leftover in (tmp, path):
            try:
                leftover.unlink(missing_ok=True)
            except OSError:
                pass
        _log(log, f"商城：图片下载失败（{exc}）")
        return False


def fetch_many(config: Any, urls: list[str], *, timeout: int, workers: int,
               log: Callable[[str], None] | None) -> list[bool]:
    """按给定并发把一批图下完，逐张返回成败（**不 fail-fast**）。"""
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(urls) or 1))) as pool:
        return list(pool.map(lambda item: fetch_image(config, item, timeout, log), urls))


def server_base(config: Any) -> str:
    """确保本地只读服务起来了，返回 `http://127.0.0.1:<port>`；起不来返回空串（调用方回退 data URI）。"""
    port = _SERVER.ensure(paths.thumb_root(config))
    return f"http://127.0.0.1:{port}" if port else ""
