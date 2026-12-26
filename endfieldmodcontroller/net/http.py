# SPDX-License-Identifier: AGPL-3.0-only
"""HTTP 与套接字原语：打开连接、探测、TCP 预检、可读性轮询。

这里只回答"怎么连、连上了没有、现在有没有数据"，不判断"该不该换线路"。"""
from __future__ import annotations

import http.client
import socket
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urlsplit

from ..messages import msg
from . import env as _env
from .constants import BASE_HEADERS, DEFAULT_LINES, DIRECT_TCP_TIMEOUT, POLL_SECONDS, Cancelled, HttpStatusError, Log
from .log import _log
from .urls import _host_of

_OPENER_CACHE: dict[str, urllib.request.OpenerDirector] = {}
_OPENER_LOCK = threading.Lock()
_KEEPALIVE_LOCAL = threading.local()
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_MIRROR_HOSTS = frozenset(_host_of(line.prefix) for line in DEFAULT_LINES[1:] if line.prefix)
_MIRROR_BYPASS_PROXY = True


def set_mirror_bypass_proxy(enabled: bool) -> None:
    global _MIRROR_BYPASS_PROXY
    _MIRROR_BYPASS_PROXY = bool(enabled)


def get_mirror_bypass_proxy() -> bool:
    return bool(_MIRROR_BYPASS_PROXY)


def _is_mirror_url(url: str) -> bool:
    host = _host_of(url).lower()
    return bool(host) and host in _MIRROR_HOSTS


def _get_opener(proxy: str) -> urllib.request.OpenerDirector:
    with _OPENER_LOCK:
        opener = _OPENER_CACHE.get(proxy)
        if opener is None:
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
            _OPENER_CACHE[proxy] = opener
        return opener


def _open(url: str, *, headers: dict[str, str] | None = None, timeout: int = 30):
    request = urllib.request.Request(url, headers={**BASE_HEADERS, **(headers or {})})
    if _MIRROR_BYPASS_PROXY and _is_mirror_url(url):
        return _NO_PROXY_OPENER.open(request, timeout=timeout)
    proxy = _env.get_proxy()
    if proxy:
        return _get_opener(proxy).open(request, timeout=timeout)
    return urllib.request.urlopen(request, timeout=timeout)


def probe(url: str, *, timeout: int = 30) -> tuple[int, bool, str, bytes, str]:
    """返回 (总大小, 是否支持 Range, 最终 URL, 首字节, Content-Type)。

    ⚠️ 2026-11-07：**顺手把前 64 字节带回来**（原来只取 1 字节的 `Range: 0-0`），
    让调用方在"开始下载"之前就能判断这条线路给的到底是不是真安装包 ——
    用户实测过的假包现场：镜像对 Release 资产返回 HTML 错误页、HTTP 状态还是 200，
    旧代码一路当 zip 下完、最后才 sha256 不符（白等十几秒）。多取的这 63 字节是同一个
    请求里的，不增加任何网络往返。
    """
    try:
        with _open(url, headers={"Range": "bytes=0-63"}, timeout=timeout) as response:
            final = response.geturl()
            content_range = response.headers.get("Content-Range") or ""
            length = response.headers.get("Content-Length") or "0"
            ctype = (response.headers.get("Content-Type") or "").split(";")[0].strip()
            head = response.read(64) or b""
        if content_range and "/" in content_range:
            total = int(content_range.rsplit("/", 1)[1])
            return total, True, final, head, ctype
        return int(length), False, final, head, ctype
    except urllib.error.HTTPError as exc:
        # HTTPError 是 URLError 的子类，会被下面那条一起吞掉 —— 但它**带文件体**，
        # 必须显式 close（实测：探测 404 时每个请求漏一个句柄，报 ResourceWarning）。
        exc.close()
    except (urllib.error.URLError, OSError, ValueError):
        pass
    try:
        with _open(url, timeout=timeout) as response:
            total = int(response.headers.get("Content-Length") or 0)
            ranges = (response.headers.get("Accept-Ranges") or "").lower() == "bytes"
            ctype = (response.headers.get("Content-Type") or "").split(";")[0].strip()
            head = response.read(64) or b""
            return total, ranges, response.geturl(), head, ctype
    except urllib.error.HTTPError as exc:
        exc.close()
        return 0, False, url, b"", ""
    except (urllib.error.URLError, OSError, ValueError):
        return 0, False, url, b"", ""


def _probe_lines(urls: list[str], *, timeout: float = 3.0, log: Log = None) -> list[str]:
    """并发预检各条线路（每条只取 1 字节），返回**真能拿到数据**的那些。

    ⚠️ 2026-10-04：多线路抢块前**必须先体检**。用户的现场是「下载速度横线、进度条不动」：
    26 个分块线程的第一次尝试全撞同一条线路，而机器上 `github.com` 被 hosts 指向
    `127.0.0.1`（加速器残留）—— 直连**连得上但一个字节都不来**，于是所有线程一起挂到超时。
    花 3 秒把这种线路挡在门外，比让几十个连接白等一分钟划算得多。

    **全都不通时原样返回** —— 预检本身不许把下载卡死（真正的原因留给下载路径去报）。
    """
    if len(urls) < 2:
        return urls

    def one(target: str) -> bool:
        try:
            with _open(target, headers={"Range": "bytes=0-0"}, timeout=timeout) as response:
                return bool(response.read(1))
        except urllib.error.HTTPError as exc:
            # 4xx/5xx 也是"这条不能用"，但它是 URLError 的子类、**带文件体**，
            # 不关会漏句柄（ResourceWarning）。
            exc.close()
            return False
        except Exception:  # noqa: BLE001 —— 任何异常都只意味着"这条现在不能用"
            return False

    try:
        with ThreadPoolExecutor(max_workers=min(8, len(urls))) as pool:
            results = list(pool.map(one, urls))
    except Exception:  # noqa: BLE001
        return urls
    alive = [target for target, ok in zip(urls, results) if ok]
    if alive and len(alive) < len(urls):
        dropped: list[str] = []
        for target, ok in zip(urls, results):
            if not ok:
                try:
                    dropped.append(urlsplit(target).netloc or target)
                except ValueError:
                    dropped.append(target)
        _log(log, f"线路预检：{'、'.join(dropped)} 连得上但取不到数据（可能是 hosts/加速器残留"
                  f"或该线路被限流），本次不参与抢块；用 {len(alive)} 条")
    return alive or urls


def _sock_timeout(response: Any, seconds: float) -> None:
    """给 `response` 底层 socket 设读超时（拿不到就静默跳过）。"""
    sock = getattr(getattr(getattr(response, "fp", None), "raw", None), "_sock", None)
    if sock is None:
        return
    try:
        sock.settimeout(seconds)
    except (OSError, ValueError):
        pass


def _restore_sock_timeout(response: Any, window: float) -> None:
    """`select()` 确认有数据后，**把读超时放回"这块的窗口"**。

    ⚠️ **为什么必须**（2026-10-03 实测）：轮询用的 `POLL_SECONDS`(1 秒) 如果一直留着，
    `response.read(READ_CHUNK)` 就只有 1 秒预算 —— 而慢线路上读满 256 KB 要几十秒
    ⇒ **每次 read 都超时** ⇒ 整包下载必然失败（用户报「下载到最后崩了」）。
    """
    _sock_timeout(response, max(1.0, float(window)))


def _readable(response: Any, wait_seconds: float) -> bool:
    """`response` 底层 socket 在 `wait_seconds` 内**有没有数据可读**。

    ⚠️ **不要用"设短超时 + 超时后重试 read()"来实现轮询**（2026-10-03 实测）：
    `http.client` 的响应对象**一旦超时就不能再读**，会抛
    `cannot read from timed out object`。`select()` 只是"看一眼有没有数据"，
    **不改变 socket 状态**，超时了可以继续等下去。

    拿不到底层 socket 时**保守地返回 True**（让调用方直接去 `read()`，
    退化成原来"靠 socket 超时"的行为，不会因为探测失败而卡住）。
    """
    import select

    sock = getattr(getattr(getattr(response, "fp", None), "raw", None), "_sock", None)
    if sock is None:
        return True
    try:
        ready, _, _ = select.select([sock], [], [], wait_seconds)
        return bool(ready)
    except (OSError, ValueError):
        return True          # 探测本身出问题就别拦着读


def _tcp_reachable(url: str, *, timeout: float = DIRECT_TCP_TIMEOUT) -> bool:
    """目标（或本地代理）能在 `timeout` 秒内建立 TCP 连接吗？

    只判"连得上/连不上"，**不读任何数据**，所以不会把"慢"误判成"不可用"。
    有代理时检代理地址 —— 那才是真正要连的对端（否则会在直连被墙的机器上误跳）。
    任何异常都保守返回 True（宁可让原来的流程去试，也不要因为预检自己出错而跳过一条线路）。
    """
    host = _host_of(url)
    port = 443
    if urlsplit(url).scheme.lower() == "http":
        port = 80
    proxy = _env.get_proxy()
    if proxy:
        parsed = urlsplit(proxy if "://" in proxy else f"http://{proxy}")
        host = parsed.hostname or host
        port = parsed.port or (443 if (parsed.scheme or "http").lower() == "https" else 80)
    if not host:
        return True
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

_DEFAULT_OPEN = _open


def _keepalive_get(url: str, *, headers: dict[str, str] | None, timeout: int,
                   cancel: Any, tolerate_error_status: bool) -> tuple[str, bytes] | None:
    """直连 HTTPS/HTTP 的线程本地 keep-alive GET；遇到重定向/代理/不支持时返回 None 回退 urllib。"""
    if _env.get_proxy():
        return None
    parts = urlsplit(url)
    scheme = (parts.scheme or "").lower()
    if scheme not in ("http", "https") or not parts.netloc:
        return None
    key = f"{scheme}://{parts.netloc}"
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    req_headers = {**BASE_HEADERS, **(headers or {}), "Connection": "keep-alive"}
    pool: dict[str, Any] = getattr(_KEEPALIVE_LOCAL, "pool", None)
    if pool is None:
        pool = {}
        _KEEPALIVE_LOCAL.pool = pool
    for attempt in range(2):
        if cancel and cancel():
            raise Cancelled(msg("download.cancelled_pause_reading"))
        conn = pool.get(key)
        reused = conn is not None
        try:
            if conn is None:
                cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
                conn = cls(parts.netloc, timeout=timeout)
                pool[key] = conn
            else:
                conn.timeout = timeout
            conn.request("GET", path, headers=req_headers)
            resp = conn.getresponse()
            status = int(resp.status)
            if status in (301, 302, 303, 307, 308):
                resp.read()
                return None
            # 若服务端主动声明关闭连接，读取后移出连接池
            conn_hdr = (resp.getheader("Connection") or "").lower()
            chunks: list[bytes] = []
            while True:
                if cancel and cancel():
                    raise Cancelled(msg("download.cancelled_pause_reading"))
                chunk = resp.read(1 << 16)
                if not chunk:
                    break
                chunks.append(chunk)
            body = b"".join(chunks)
            if conn_hdr == "close":
                try:
                    conn.close()
                except OSError:
                    pass
                pool.pop(key, None)
            if status >= 400:
                if tolerate_error_status and body:
                    return url, body
                raise HttpStatusError(status, url)
            return url, body
        except (HttpStatusError, Cancelled):
            raise
        except (http.client.HTTPException, OSError):
            try:
                if conn is not None:
                    conn.close()
            except OSError:
                pass
            pool.pop(key, None)
            if reused and attempt == 0:
                continue
            return None
    return None


def read_body(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 25,
    cancel: Any = None,
    tolerate_error_status: bool = False,
) -> tuple[str, bytes]:
    """读完整正文（HTML / JSON 这类小请求），返回 `(最终 URL, 内容)`。

    *cancel*：**读取期间也要能被叫停** —— 每秒醒一次检查 `cancel()`，被叫停抛 `Cancelled`
    （不是线路故障，调用方别因此去换下一条线路）。
    *tolerate_error_status*：站点用 4xx/5xx 也带正文时别把正文丢掉（`reshade.me` 首页恒定
    500，但正文里有 ReShade 版本号）；容忍时只回正文，错误码由调用方自己判断够不够用。
    非容忍时抛 `HttpStatusError`（带 code/url），用例层据此记账，不需要 import urllib。
    """
    keepalive = (
        _keepalive_get(
            url, headers=headers, timeout=timeout,
            cancel=cancel, tolerate_error_status=tolerate_error_status)
        if _open is _DEFAULT_OPEN else None
    )
    if keepalive is not None:
        return keepalive
    try:
        with _open(url, headers=headers, timeout=timeout) as response:
            final = response.geturl()
            waited = 0.0
            window = float(max(int(timeout), 1))
            chunks: list[bytes] = []
            while True:
                if cancel and cancel():
                    raise Cancelled(msg("download.cancelled_pause_reading"))
                # 用 `select()` 探测可读，**绝不重试 read()** —— http.client 的响应对象
                # 一旦超时就不能再读（cannot read from timed out object）。
                if not _readable(response, POLL_SECONDS):
                    waited += POLL_SECONDS
                    if waited >= window:
                        raise TimeoutError(
                            msg("download.read_timeout", url=url, waited=waited))
                    continue
                chunk = response.read(1 << 16)
                if not chunk:
                    break
                chunks.append(chunk)
                waited = 0.0
            return final, b"".join(chunks)
    except urllib.error.HTTPError as exc:
        # ⚠️ `HTTPError` 是**带文件体**的对象：读完必须 close，否则句柄挂到 GC 才释放
        # （实测：`ResourceWarning: Implicitly cleaning up <HTTPError 500>`）。
        try:
            if tolerate_error_status:
                try:
                    body = exc.read()
                except OSError:
                    body = b""
                if body:
                    return (exc.geturl() or url), body
            raise HttpStatusError(exc.code, exc.geturl() or url) from exc
        finally:
            exc.close()
