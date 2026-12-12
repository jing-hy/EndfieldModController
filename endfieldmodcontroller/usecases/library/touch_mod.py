# SPDX-License-Identifier: AGPL-3.0-only
r"""触摸形变 Mod（EndfieldJiggle）：**识别 + 归一 + 本地收编**，全程不联网。

2026-12-12 用户拍板（卡 #40）：EndfieldJiggle 本质上就是一个 XXMI/EFMI 框架下的
**Mod 目录** —— 本程序**不再提供它的独立下载**，由用户自己到上游下载、拖进 Mod 库；
这里只把"识别与注入"并进通用 Mod 管线（库扫描识别 → 勾选 → staging 铺进 EFMI Mods）。

于是这个模块只剩三件事，**没有一行网络代码**：

1. **识别**：复用 `classify.is_touch_mod`（认 `EndfieldJiggle.ini` 与目录名特征词），
   不另写一套判据；
2. **归一**：扫到触摸 Mod 而缺 sidecar 时补 `kind=assist` / 子类「其它辅助」/
   显示名「EndfieldJiggle（触摸形变）」/ 版本号 —— **只在缺失时写**，幂等；
   版本从目录名或 ini 首部注释读，**绝不联网**；
3. **本地收编**：老版本留下的 `<runtime>/jiggle_efmi/_payload/EndfieldJiggleEFMI`
   与旧版直接铺在 EFMI Mods 顶层的那份 → **无网络**搬进库（先复制成功再移除来源）。

界线（见 `usecases/library/ports.py`）：**凡是碰文件系统的动作都走端口** ——
"有没有、列一层"（`files.is_dir` / `is_file` / `exists` / `children`）与
读写、搬树一样是"怎么动手"（`files.load_sidecar` / `write_text` / `make_dirs` /
`library_conflict` / `copy_tree` / `remove_tree`，`ini.read_text`）。
所以本文件里没有 `open()`，也没有 `import os` / `shutil`。

⚠️ 上游许可（GPL-3.0-only）只在文档里说明，本模块**不下载、不缓存、不随包分发**它。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

from ...messages import msg
from ...mods.constants import ASSIST_GROUP_OTHER, TOUCH_INI_NAME
from ...mods.text import stable_id
from . import classify as _classify
from .ports import Ports

Log = Callable[[str], None] | None

#: 上游仓库（设置页那个「上游仓库」按钮就是这个地址；这里只有字符串，不发请求）。
UPSTREAM_REPO = "woakato/EndfieldJiggle-EFMI"
UPSTREAM_URL = f"https://github.com/{UPSTREAM_REPO}"

#: 它在库里的标准目录名（上游纯 Mod 包解开就是这个名字）。
MOD_DIR_NAME = "EndfieldJiggleEFMI"

#: 辅助 Mod 页里显示的名字（与用户在卡片上看到的一致）。
DISPLAY_NAME = "EndfieldJiggle（触摸形变）"

#: 老版本组件目录（`<runtime>/jiggle_efmi`）下的载荷子目录 —— 只作**本地收编源**读取。
PAYLOAD_DIRNAME = "_payload"

#: 版本号：目录名里的 `v0.2.2` 或 ini 首部注释里的 `v0.2.2`（两处都是上游的写法）。
_VERSION_RE = re.compile(r"[vV](\d+(?:\.\d+)+)")

#: 读 ini 首部时最多看这么多行（版本号一定在前几行注释里，别为它读整个文件）。
INI_HEAD_LINES = 40


def _log(log: Log, message: str) -> None:
    if log:
        try:
            log(message)
        except Exception:  # noqa: BLE001 —— 记账失败不该让收编失败
            pass


# ---------------------------------------------------------------- 识别与定位
def is_touch(ports: Ports, path: Path | None, rel_parts: tuple[str, ...] | list[str] = ()) -> bool:
    """这个目录是不是触摸形变 Mod（判据只在 `classify.is_touch_mod` 一处）。"""
    return _classify.is_touch_mod(ports, path, tuple(rel_parts))


def find_in_library(ports: Ports, library_root: Path) -> Path | None:
    """在 Mod 库里找触摸 Mod（用户可能改过目录名 ⇒ 用判据认，不认死名字）。"""
    root = Path(library_root)
    try:
        children = ports.files.children(root)
    except OSError:
        return None
    for child in children:
        if not ports.files.is_dir(child) or child.name.startswith(("_", ".")):
            continue
        if is_touch(ports, child, (child.name,)):
            return child
    return None


def legacy_payload_dir(config: Any) -> Path:
    """老版本留下的本地载荷目录（`<runtime>/jiggle_efmi/_payload/EndfieldJiggleEFMI`）。"""
    return Path(config.jiggle_efmi_path) / PAYLOAD_DIRNAME / MOD_DIR_NAME


def legacy_staging_dir(config: Any) -> Path:
    """旧版直接铺在 EFMI Mods 顶层的那份（迁移源；EFMI 是 include_recursive）。"""
    return Path(config.staging_mods_path) / MOD_DIR_NAME


# ---------------------------------------------------------------- 版本号（不联网）
def version_from_dirname(path: Path) -> str:
    """目录名里的版本号（`EndfieldJiggleEFMI-v0.2.2` ⇒ `0.2.2`；没有返回空串）。"""
    match = _VERSION_RE.search(Path(path).name)
    return match.group(1) if match else ""


def version_from_ini(ports: Ports, mod_dir: Path) -> str:
    """ini 首部注释里的版本号（读不到就返回空串，不猜）。"""
    ini = Path(mod_dir) / TOUCH_INI_NAME
    if not ports.files.is_file(ini):
        return ""
    try:
        text = ports.ini.read_text(ini)
    except OSError:
        return ""
    for line in text.splitlines()[:INI_HEAD_LINES]:
        match = _VERSION_RE.search(line)
        if match:
            return match.group(1)
    return ""


def read_version(ports: Ports, mod_dir: Path) -> str:
    """这份 Mod 的版本号：**先 sidecar，再目录名，最后 ini 首部**（都读不到就是空串）。

    ⚠️ 顺序有意义：用户从上游重新下载新版本拖进库时，目录名才跟着变；sidecar 是上一次
    归一写下的，可能落后一代 —— 但它是**我们自己的记录**，与界面显示要保持一致，
    所以先读它；目录名/ini 是"这份东西自己声称的版本"，作为兜底。
    """
    meta = ports.files.load_sidecar(Path(mod_dir))
    version = str(meta.get("version") or meta.get("jiggle_version") or "").strip().lstrip("vV")
    if version:
        return version
    from_name = version_from_dirname(mod_dir) or version_from_ini(ports, mod_dir)
    return from_name


# ---------------------------------------------------------------- 归一（只在缺失时写）
def _mod_name(meta: dict[str, Any], mod_dir: Path) -> str:
    return str(meta.get("name") or DISPLAY_NAME or Path(mod_dir).name)


def _mod_id(mod_dir: Path, name: str) -> str:
    """与 `scan._make_mod_info` 同一口径的稳定 id（勾选状态按它对得上）。"""
    return str(stable_id(str(Path(mod_dir).resolve()), name))


def _needs_normalize(meta: dict[str, Any]) -> bool:
    """缺哪一项要补：kind / 子类 / 显示名 / 版本号。"""
    if str(meta.get("kind") or "").strip().lower() != "assist":
        return True
    if str(meta.get("group") or "").strip() != ASSIST_GROUP_OTHER:
        return True
    if not str(meta.get("name") or "").strip():
        return True
    return not str(meta.get("version") or meta.get("jiggle_version") or "").strip()


def normalize_sidecar(ports: Ports, mod_dir: Path, *, version: str = "",
                      log: Log = None) -> bool:
    """给库里这份触摸 Mod 补 sidecar：`kind=assist` ⇒ 辅助 Mod 页可见、不参与同角色互斥。

    **只在缺失时写**（幂等）：四项（kind / 子类 / 显示名 / 版本号）都齐就一个字节都不动，
    用户自己改过的显示名、分类也不会被覆盖。
    返回 **True = 这一次真的写了**。
    """
    target = Path(mod_dir)
    meta = dict(ports.files.load_sidecar(target) or {})
    if not _needs_normalize(meta):
        return False
    payload = dict(meta)
    payload.setdefault("name", DISPLAY_NAME)
    payload.setdefault("id", _mod_id(target, _mod_name(meta, target)))
    payload["kind"] = "assist"
    payload["group"] = ASSIST_GROUP_OTHER
    payload.setdefault("source", UPSTREAM_URL)
    resolved = str(version or "").strip().lstrip("vV") or read_version(ports, target)
    if resolved:
        payload["version"] = resolved
    try:
        ports.files.write_text(target / "mod.meta.json", _json_text(payload))
    except OSError as exc:  # noqa: BLE001 —— 写不进 sidecar 不该让识别失败
        _log(log, f"⚠ 写 EndfieldJiggle 的 mod.meta.json 失败: {exc}")
        return False
    _log(log, f"EndfieldJiggle：已补 sidecar（{target.name}，v{payload.get('version') or '?'}）")
    return True


def _json_text(payload: dict[str, Any]) -> str:
    """sidecar 的文本形态（缩进两格、保留中文，与其它 sidecar 一致）。"""
    import json

    return json.dumps(payload, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 本地收编（无网络）
def _adopt(ports: Ports, source: Path, library_root: Path, *, log: Log = None) -> dict[str, Any]:
    """把库外那份**整体搬进库**：先复制成功，再移除来源。

    ⚠️ 顺序不能反：先删再复制，中途失败就等于把用户手上唯一那份删了。
    """
    guard = ports.files.library_conflict(library_root, source)
    if guard:
        return {"ok": False, "skipped": True, "reason": "library-guard",
                "message": msg("library.adopt_blocked", source=source, reason=guard)}
    target = Path(library_root) / MOD_DIR_NAME
    if ports.files.exists(target):
        target = Path(library_root) / f"{MOD_DIR_NAME}_imported"
    try:
        ports.files.make_dirs(target.parent)
        ports.files.copy_tree(source, target)
    except OSError as exc:
        return {"ok": False, "message": msg("library.adopt_failed", name=source.name,
                                            error=exc)}
    normalize_sidecar(ports, target, log=log)
    removed = False
    try:
        ports.files.remove_tree(source)
        removed = True
    except OSError as exc:  # noqa: BLE001 —— 收进库已经成功，删不掉来源只是留个副本
        _log(log, f"WARN 移除收编来源失败（{source}）: {exc}")
    _log(log, f"EndfieldJiggle：已把 {source} 收进 Mod 库（{target}）")
    return {"ok": True, "changed": True, "adopted": True, "path": str(target),
            "removed_source": removed, "moved_from": str(source),
            "version": read_version(ports, target),
            "message": msg("library.jiggle_adopted")}


# ---------------------------------------------------------------- 对外的两件事
def ensure_in_library(ports: Ports, config: Any, log: Log = None) -> dict[str, Any]:
    """一键启动 / 生成控制器共用：保证触摸 Mod **被识别进库**（**不下载、不安装**）。

    三步（每一步都是纯本地动作）：

    1. 库里已有 ⇒ 缺 sidecar 就补（归一），**不改勾选**（用户关掉就保持关）；
    2. 库里没有、但有老版本留下的本地载荷 / 旧版铺在 Mods 顶层的那份 ⇒ 收编进库；
    3. 都没有 ⇒ 什么都不做，如实说「这是可选 Mod，去上游下载后拖进库即可识别」。
    """
    library_root = Path(config.library_path)
    found = find_in_library(ports, library_root)
    if found is not None:
        changed = normalize_sidecar(ports, found, log=log)
        # 库里已经有了，而旧版那份**还铺在 EFMI\Mods 顶层** ⇒ 清掉旧副本：
        # EFMI 是 include_recursive，两份同 namespace 会互相打架（与 staging 的语义一致：
        # Mods 顶层是控制器地盘，用户要的那份在库里）。
        stale = legacy_staging_dir(config)
        if ports.files.is_dir(stale) and not ports.files.library_conflict(library_root, stale):
            try:
                ports.files.remove_tree(stale)
                changed = True
                _log(log, f"EndfieldJiggle：已清掉 EFMI\\Mods 里的旧副本（{stale}）")
            except OSError as exc:  # noqa: BLE001 —— 清不掉只记一条，不影响识别
                _log(log, f"WARN 清掉 EFMI\\Mods 里的旧副本失败: {exc}")
        return {"ok": True, "changed": changed, "in_library": True, "path": str(found),
                "version": read_version(ports, found),
                "message": msg("library.jiggle_in_library")}

    for source in (legacy_payload_dir(config), legacy_staging_dir(config)):
        if not ports.files.is_dir(source):
            continue
        if not is_touch(ports, source, (Path(source).name,)):
            continue
        return _adopt(ports, Path(source), library_root, log=log)

    return {"ok": True, "changed": False, "in_library": False, "skipped": True,
            "message": msg("library.jiggle_optional_no_download")}


def status(ports: Ports, config: Any) -> dict[str, Any]:
    """它现在在不在库、在哪个目录、什么版本、是否勾选（**只读**）。"""
    library_root = Path(config.library_path)
    found = find_in_library(ports, library_root)
    selected = {str(x) for x in (config.selected_mods or [])}
    if found is None:
        return {
            "in_library": False,
            "dir": str(library_root / MOD_DIR_NAME),
            "name": DISPLAY_NAME,
            "version": "",
            "selected": False,
            "upstream": UPSTREAM_URL,
            "license": "GPL-3.0-only",
            "message": msg("library.jiggle_optional"),
        }
    meta = ports.files.load_sidecar(found) or {}
    name = _mod_name(meta, found)
    mod_id = str(meta.get("id") or _mod_id(found, name))
    return {
        "in_library": True,
        "dir": str(found),
        "name": name,
        "version": read_version(ports, found),
        "selected": mod_id in selected,
        "id": mod_id,
        "upstream": UPSTREAM_URL,
        "license": "GPL-3.0-only",
        "message": msg("library.jiggle_in_library_hint"),
    }
