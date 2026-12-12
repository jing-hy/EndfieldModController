# SPDX-License-Identifier: AGPL-3.0-only
"""压缩包的**动手侧**：取回资产、解包、按 basename 挑成员、逐文件原子合并。

上游安装包的层级随版本变（`XXMI/Resources/...` / `d3d11.dll` 在根），所以挑成员按
**文件名**而不是固定路径 —— 这一条拆包前就是这么写的，别改成路径匹配。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .. import dependencies, fsutil
from ..messages import msg
from . import files as _files


def fetch(url: str, dest: Path, *, chunk_callback: Callable[[int, int], None] | None = None,
          expected_sha256: str = "", log: Callable[[str], None] | None = None) -> Any:
    """下载到 `dest`（一律走 `dependencies._http_get` —— 它会自动换镜像线路）。"""
    return dependencies._http_get(
        url,
        Path(dest),
        chunk_callback=chunk_callback,
        expected_sha256=expected_sha256,
        # ⚠️ 把日志接到 fastnet 上：直连被掐时它会**自动换镜像线路**，
        # 那些"尝试直连 / 换线路 X"的行如果不写出来，用户看到的就是**界面一动不动**。
        #（2026-10-03 实测：XXMI 下载卡了十几分钟、日志停在"checking"，看不出任何原因。）
        log=log,
    )


def fetch_bytes(url: str, *, expected_sha256: str = "") -> bytes:
    """下载到**内存**（XXMI-Libs 的 `Manifest.json` 只有几 KB，落盘再读没有意义）。"""
    body = dependencies._http_get(url, expected_sha256=expected_sha256)
    assert isinstance(body, bytes)
    return body


def extract_archive(archive: Path, dest: Path) -> None:
    """解压到 `dest`（`strip_root=True`：包里若只有一个顶层目录，去掉它）。"""
    dependencies.extract_archive(Path(archive), Path(dest), strip_root=True)


def pick_members(root: Path, names: tuple[str, ...], *, parent: str = "") -> list[Path]:
    """`root` 下**文件名命中 `names`** 的文件；给 `parent` 时还要求它的上级目录名等于它。

    为什么按文件名而不是路径：上游包的层级会变（`x/DLSS5_Feed.fx` / `a/b/...`），
    而"只认那几个文件名"这条判据是**没放松过**的（见 `constants.STREAMLINE_WANTED`）。
    """
    wanted = {name.lower() for name in names}
    wanted_parent = parent.lower()
    picked: list[Path] = []
    for item in sorted(Path(root).rglob("*")):
        if not item.is_file() or item.name.lower() not in wanted:
            continue
        if wanted_parent and item.parent.name.lower() != wanted_parent:
            continue
        picked.append(item)
    return picked


def merge_tree(staging: Path, target: Path) -> None:
    """把解压出来的整棵树**逐文件原子替换**合并进 `target`。

    2026-10-01 修（⑧）：原先直接解压进 target（copytree 合并语义）—— 更新时
    旧版本文件不会被清掉，`_find_xxmi_exe` 的 rglob 兜底可能命中旧版 Launcher
    并写进配置；中途失败还会留下"半新半旧"且无从回滚。
    现在：先解压到临时目录 → 校验非空 → **逐文件原子替换**合并进 target。
    刻意**不删除新包里没有的文件**：target 里还有 EFMI / Mods / 用户配置，
    整目录替换会把它们一起弄丢。
    """
    entries = [item for item in Path(staging).rglob("*") if item.is_file()]
    if not entries:
        raise RuntimeError(msg("builtin.extract_empty"))
    for item in entries:
        destination = Path(target) / item.relative_to(Path(staging))
        destination.parent.mkdir(parents=True, exist_ok=True)
        fsutil.write_bytes_atomic(destination, item.read_bytes())


def install_archive(
    url: str,
    asset_name: str,
    target: Path,
    byte_progress: Any = None,
    index: int = 1,
    total: int = 1,
    key: str = "builtin",
    expected_sha256: str = "",
    log: Callable[[str], None] | None = None,     # ⚠️ 原来函数体里用了 `log=log` 却没有这个形参
) -> None:
    """**把资产拿到手并解到 `target`**（离线包是本地路径时一个请求都不发）。"""
    Path(target).mkdir(parents=True, exist_ok=True)
    with _files.temporary("mc-builtin-") as tmp:
        local = Path(url)
        if local.is_file():
            # ★ 离线依赖包（2026-10-12）：`url` 是本地文件路径 ⇒ 一个请求都不发。
            #   仍然照走 sha256 校验（离线包也可能被第三方网盘换过）。
            if expected_sha256:
                got = fsutil.sha256_file(local)
                if got and got.lower() != expected_sha256.lower():
                    raise RuntimeError(msg(
                        "builtin.offline_sha256_mismatch", asset=asset_name,
                        expected=expected_sha256[:16], actual=got[:16]))
            if log:
                log(f"使用离线依赖包：{asset_name}"
                    f"（{local.stat().st_size / 1048576:.1f} MB，跳过下载）")
            archive = local
        else:
            archive = fetch(
                url,
                Path(tmp) / asset_name,
                chunk_callback=(lambda received, expected: byte_progress(index, total, key, received, expected)) if byte_progress else None,
                expected_sha256=expected_sha256,
                log=log,
            )
        assert isinstance(archive, Path)
        staging = Path(tmp) / "unpacked"
        extract_archive(archive, staging)
        merge_tree(staging, Path(target))