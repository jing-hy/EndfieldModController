# SPDX-License-Identifier: AGPL-3.0-only
"""程序自更新的端口实现：把 usecases/appupdate/ports.py 的每个方法**薄转发**。

设计约束（改这个文件前先读）：

* **零判断**：这里只做转发与形状适配。"要不要更新、装哪一份、按什么顺序"一律在
  usecases/appupdate/；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 selfupdate.py 一一对应；
* **转发用模块属性**（_files.read_cache / _upstream.latest_release），
  不用 from ... import read_cache —— 测试按模块属性打桩时才能生效；
* **门面的打桩点由组合根注入**：is_frozen / executable_path / _fetch_json / _sha256 /
  _read_cache / _read_applied / VBS_TEMPLATE 都是 selfupdate 上的旧 patch 点，
  所以这里的对应方法先问注入进来的那一份（没注入才退回接口层实现）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import edition
from ..appupdate import download as _download
from ..appupdate import files as _files
from ..appupdate import payload as _payload
from ..appupdate import runtime_env as _runtime_env
from ..appupdate import script as _script
from ..appupdate import upstream as _upstream

Logger = Callable[[str], None] | None


class AppUpdatePorts:
    """七个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 Protocol 描述形状，结构化满足即可。
    """

    __slots__ = ("upstream", "files", "payload", "runtime_env", "script", "download", "observe")

    def __init__(self, *,
                 is_frozen: Callable[[], bool] | None = None,
                 executable_path: Callable[[], Any] | None = None,
                 fetch_json: Callable[..., Any] | None = None,
                 sha256: Callable[[Any], str] | None = None,
                 template: Callable[[], str] | None = None,
                 read_cache: Callable[[Any], dict[str, Any]] | None = None,
                 read_applied: Callable[[Any], dict[str, Any]] | None = None,
                 cache_path: Callable[[Any], Any] | None = None) -> None:
        self.upstream = UpstreamAdapter(fetch_json=fetch_json)
        self.files = FilesAdapter(read_cache=read_cache, read_applied=read_applied,
                                  cache_path=cache_path)
        self.payload = PayloadAdapter(sha256=sha256)
        self.runtime_env = RuntimeEnvAdapter(is_frozen=is_frozen,
                                             executable_path=executable_path)
        self.script = ScriptAdapter(template=template)
        self.download = DownloadAdapter()
        self.observe = ObserveAdapter()


def build_ports(**kwargs: Any) -> AppUpdatePorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return AppUpdatePorts(**kwargs)


class UpstreamAdapter:
    """上游事实（GitHub 两条路线 + 补全 + 排序口径）。"""

    def __init__(self, *, fetch_json: Callable[..., Any] | None = None) -> None:
        self._fetch_json = fetch_json

    def latest_release(self, repo_slug: str) -> dict[str, Any]:
        return _upstream.latest_release(repo_slug)

    def list_releases(self, repo_slug: str) -> dict[str, Any]:
        return _upstream.list_releases(repo_slug)

    def enrich(self, release: dict[str, Any], *, timeout: int = 25,
               log: Logger = None) -> None:
        return _upstream.enrich_with_api(release, fetch_json=self._fetch_json,
                                         timeout=timeout, log=log)

    def asset_sort_key(self, asset: dict[str, Any]) -> tuple:
        return _upstream.asset_sort_key(asset)


class FilesAdapter:
    """更新目录与缓存读写、安装记录、复制副本、残留清理。"""

    def __init__(self, *,
                 read_cache: Callable[[Any], dict[str, Any]] | None = None,
                 read_applied: Callable[[Any], dict[str, Any]] | None = None,
                 cache_path: Callable[[Any], Any] | None = None) -> None:
        self._read_cache = read_cache
        self._read_applied = read_applied
        self._cache_path = cache_path

    def update_dir(self, config: Any) -> Any:
        return _files.update_dir(config)

    def cache_path(self, config: Any) -> Any:
        provider = self._cache_path or _files.cache_path
        return provider(config)

    def applied_path(self, config: Any) -> Any:
        return _files.applied_path(config)

    def is_file(self, path: Any) -> bool:
        return _files.is_file(path)

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(path)

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(path)

    def mtime(self, path: Any) -> float:
        return _files.mtime(path)

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(path)

    def unlink(self, path: Any) -> None:
        return _files.unlink(path)

    def copy(self, src: Any, dest: Any) -> None:
        return _files.copy(src, dest)

    def list_dir(self, path: Any) -> list[Any]:
        return _files.list_dir(path)

    def list_payloads(self, config: Any) -> list[Any]:
        return _files.list_payloads(config)

    def read_cache(self, config: Any) -> dict[str, Any]:
        provider = self._read_cache or _files.read_cache
        return provider(config)

    def write_cache(self, config: Any, data: dict[str, Any]) -> None:
        return _files.write_cache(config, data)

    def read_applied(self, config: Any) -> dict[str, Any]:
        provider = self._read_applied or _files.read_applied
        return provider(config)

    def write_applied(self, config: Any, payload: Any, *, tag: str, sha: str,
                      at: int) -> None:
        return _files.write_applied(config, payload, tag=tag, sha=sha, at=at)

    def cleanup_artifacts(self, exe: Any) -> list[str]:
        return _files.cleanup_artifacts(exe)

    def purge_older(self, root: Any, cutoff: float) -> list[str]:
        return _files.purge_older(root, cutoff)

    def url_basename(self, url: str) -> str:
        return _files.url_basename(url)


class PayloadAdapter:
    """载荷本体的事实。"""

    def __init__(self, *, sha256: Callable[[Any], str] | None = None) -> None:
        self._sha256 = sha256

    def sha256(self, path: Any) -> str:
        provider = self._sha256 or _payload.sha256
        return provider(path)

    def looks_like_exe(self, path: Any) -> bool:
        return _payload.looks_like_exe(path)

    def extract_exe(self, payload: Any) -> Any:
        return _payload.extract_exe(payload)


class RuntimeEnvAdapter:
    """打包运行 / exe 路径 / 拉起脚本宿主（门面的 is_frozen / executable_path 打桩点）。"""

    def __init__(self, *,
                 is_frozen: Callable[[], bool] | None = None,
                 executable_path: Callable[[], Any] | None = None) -> None:
        self._is_frozen = is_frozen
        self._executable_path = executable_path

    def is_frozen(self) -> bool:
        provider = self._is_frozen or _runtime_env.is_frozen
        return bool(provider())

    def executable_path(self) -> Any:
        provider = self._executable_path or _runtime_env.executable_path
        return provider()

    def spawn_script(self, script: Any, args: list[str], *, log: Logger = None) -> Any:
        return _runtime_env.spawn_script(Path(script), list(args), log=log)


class ScriptAdapter:
    """VBS 脚本：模板 / 纯 ASCII 校验 / 落盘。"""

    def __init__(self, *, template: Callable[[], str] | None = None) -> None:
        self._template = template

    def template(self) -> str:
        provider = self._template or _script.template
        return provider()

    def ensure_ascii(self, text: str) -> str:
        return _script.ensure_ascii(text)

    def write_script(self, text: str, dest: Any) -> None:
        return _script.write_script(text, Path(dest))


class DownloadAdapter:
    """多线下载器（含它自己的第一道 sha256 校验）。"""

    def fetch(self, url: str, target: Any, *, digest: str = "", log: Logger = None,
              timeout: int = 900, progress: Callable[[int, int], None] = None) -> Any:
        return _download.download(url, Path(target), digest=digest, log=log,
                                  timeout=timeout, progress=progress)


class ObserveAdapter:
    """环境事实：版本形态。"""

    def is_lite(self) -> bool:
        return edition.is_lite()
