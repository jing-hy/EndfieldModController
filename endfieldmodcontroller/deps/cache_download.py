# SPDX-License-Identifier: AGPL-3.0-only
"""下载缓存：同一 URL 已经下过就直接复用（命中也要复核哈希）。

**只搬家，不改实现**（主控合并后会与 #42 的下载链路收敛成一份）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..messages import msg
from . import http as _http


def sha256_file(path: Path) -> str:
    """复用 fsutil 的实现（原先这里是第 6 份手写 sha256）。"""
    from .. import fsutil

    return fsutil.sha256_file(path)


def cache_dir() -> Path:
    """依赖安装包的下载缓存目录（`<runtime>/_downloads`）。

    ⚠️ 实现收敛到 `fsutil.downloads_cache_dir()`（2026-10-04）：`updates._cache_dir`
    原先与之逐字节相同，两份各改一处迟早漂移。
    """
    from .. import fsutil

    return fsutil.downloads_cache_dir()


def download(url: str, dest: Path, chunk_callback: Callable[[int, int], None] | None = None,
             *, expected_sha256: str = "") -> Path:
    """下载依赖包：走 fastnet（慢/抖时临时并发，直连不通时临时换镜像线路）。

    **同一 URL 已经下过就直接复用缓存** —— 以前下载目标是调用方给的临时目录
    （`tempfile.TemporaryDirectory`），用完即弃，于是"明明装过一次，再更新还要
    重新下载一遍"。缓存落在 `<runtime>/_downloads/<文件名>`，并配一份
    `<文件名>.url` 记录来源；只有 URL 完全一致才复用，避免误用旧包。

    ⚠️ `expected_sha256`（2026-10-04 补）：GitHub Release 的 asset 自带 `digest`，
    而依赖包下完会被**直接解压进 `_deps\\`**（`update_all` 是先 `rmtree` 再解压，
    失败无回滚）—— 不校验就等于"镜像/中间人给什么就装什么"。`runtime_deps` 与
    `selfupdate` 早就传了 digest，只有依赖这条链路没传，这里补上。
    **缓存命中时也要校验**：只在下完之后校验的话，一个被截断的缓存会被无限复用。
    """
    from .. import fastnet

    target = cache_dir() / dest.name if dest.name else dest
    meta = target.with_name(target.name + ".url")
    if target.is_file() and meta.is_file():
        try:
            if meta.read_text(encoding="utf-8").strip() == url and target.stat().st_size > 0:
                if not expected_sha256 or (
                    sha256_file(target).lower() == fastnet.norm_sha256(expected_sha256)
                ):
                    size = target.stat().st_size
                    if chunk_callback:
                        chunk_callback(size, size)
                    return target
                # 缓存内容与期望不符：丢掉它，老老实实重下
                try:
                    target.unlink()
                except OSError:
                    pass
        except OSError:
            pass

    def on_progress(done: int, total: int) -> None:
        if chunk_callback:
            chunk_callback(done, total)

    target.parent.mkdir(parents=True, exist_ok=True)
    report = fastnet.download(url, target, progress=on_progress, timeout=60,
                              expected_sha256=expected_sha256)
    if not report.ok:
        raise RuntimeError(report.message)
    try:
        meta.write_text(url, encoding="utf-8")
    except OSError:
        pass
    return target


def download_for_spec(spec: object, work_dir: Path,
                      chunk_callback: Callable[[int, int], None] | None = None,
                      *, fetch_json: Callable[[str], dict] | None = None,
                      latest_gamebanana_file: Callable[[dict, str], dict | None] | None = None,
                      ) -> tuple[Path, str]:
    """按 `spec.source` 取回安装包，返回 `(落地的临时路径, 远端版本号或时间戳)`。

    两个上游钩子（`fetch_json` / `latest_gamebanana_file`）由门面注入 ——
    本模块只管"怎么下一个文件"，**挑哪个文件 / 哪个资产是判断**（在 `deps/upstream.py`
    与用例层 `usecases/deps/plan.py`）。
    """
    source = getattr(spec, "source", "")
    if source == "gamebanana_mod" and getattr(spec, "gamebanana_id", None):
        gamebanana_id = getattr(spec, "gamebanana_id")
        file_name_contains = str(getattr(spec, "file_name_contains", "") or "")
        profile = (fetch_json or _default_fetch_json)(
            f"https://gamebanana.com/apiv11/Mod/{gamebanana_id}/ProfilePage")
        picker = latest_gamebanana_file or _default_latest_gamebanana_file
        file_info = picker(profile, file_name_contains)
        if not file_info:
            # 报错要把「页面上到底有哪些文件」带出来 —— 否则只知道「没有可下载文件」，
            # 分不清是上游改名了、还是被归档了。
            available = "、".join(
                str(item.get("_sFile") or "?")
                for item in (profile.get("_aFiles") or [])[:8]
                if isinstance(item, dict)
            )
            raise RuntimeError(msg(
                "download.gamebanana_no_file",
                mod_id=gamebanana_id, contains=file_name_contains,
                available=available or msg("download.gamebanana_no_file_listed"),
            ))
        url = str(file_info.get("_sDownloadUrl") or "")
        if not url:
            raise RuntimeError("GameBanana file has no download URL")
        file_name = str(file_info.get("_sFile") or "dependency.bin")
        version = str(file_info.get("_tsDateAdded") or "")
        return download(url, work_dir / file_name, chunk_callback), version  # type: ignore[return-value]

    if source == "github_release" and getattr(spec, "repo", ""):
        from .. import github
        from . import upstream as _upstream

        release = github.releases_latest(str(spec.repo))
        asset = _upstream.pick_github_asset(release, str(getattr(spec, "asset_pattern", "") or ""))
        if asset is None:
            raise RuntimeError(f"no GitHub release asset matched {getattr(spec, 'asset_pattern', '')!r}")
        url = str(asset.get("browser_download_url") or "")
        # GitHub 对每个 asset 给 `digest`（`sha256:<hex>`）；拿得到就**校验**，拿不到就不校验
        # （老 API / 自建镜像可能没有这个字段，不能因此让依赖装不上）。
        digest = str(asset.get("digest") or "")
        return download(url, work_dir / str(asset.get("name") or "dependency.bin"),
                        chunk_callback, expected_sha256=digest), str(release.get("tag_name") or "")  # type: ignore[return-value]

    if source == "url" and getattr(spec, "url", ""):
        spec_url = str(spec.url)
        target = work_dir / Path(spec_url).name
        downloaded = download(spec_url, target, chunk_callback)
        assert isinstance(downloaded, Path)
        return downloaded, str(getattr(spec, "version", "") or "") or sha256_file(downloaded)  # type: ignore[return-value]

    raise RuntimeError(f"unsupported dependency source: {source!r}")


def _default_fetch_json(url: str) -> dict:
    return _http.fetch_json(url)


def _default_latest_gamebanana_file(profile: dict, name_contains: str) -> dict | None:
    from . import upstream as _upstream

    return _upstream.latest_gamebanana_file(profile, name_contains)
