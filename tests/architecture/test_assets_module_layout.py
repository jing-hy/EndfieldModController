# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产（assets/ + usecases/assets/）拆完后的**结构守护**（2026-12 v2 重构 · 卡 #30）。

拆包拿到的性质靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 runtime_assets.py 一个文件 1760 行 / 40+ 个定义，
   结构树上的「模块」只是行号区间，评审与单测都落不到文件上；
2. **领域不摸 OS** —— usecases/assets/ 里没有 os / subprocess / winreg / urllib / threading，
   也不直接 open / 读写字面量（一切落到端口）；
3. **依赖单向** —— 接口层 assets/ 不 import usecases/adapters/门面；用例层不 import adapters；
   适配层不 import usecases；用例层只认识接口层的**纯数据**（constants / models）；
4. **端口由领域定、接口实现** —— ports.py 声明的每个方法都由 adapters/assets_ports.py 实现，
   缺一个运行时就是 AttributeError，而且是在一键启动中途才炸；
5. **门面不着地** —— runtime_assets.py 只剩 re-export / 转发 / 注入：不 import lzma / zipfile /
   threading，不出现 os.replace，每个编排 wrapper 都真的注入了 build_ports()。

判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
import inspect
from pathlib import Path

from endfieldmodcontroller import runtime_assets
from endfieldmodcontroller.adapters import assets_ports as adapters_module
from endfieldmodcontroller.assets import constants as iface_constants
from endfieldmodcontroller.assets import models as iface_models
from endfieldmodcontroller.usecases.assets import ports as ports_module

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
IFACE = PKG / "assets"
UC = PKG / "usecases" / "assets"
FACADE = PKG / "runtime_assets.py"

#: 接口层文件（怎么动手）
IFACE_MODULES = {"archives", "clock", "constants", "digest", "models", "packing",
                 "probes", "roots", "stamps"}
#: 用例层文件（顺序 + 判断）
UC_MODULES = {"baseline", "bundle", "dlssnr", "expand", "importing", "install",
              "ports", "repair", "retire", "sources", "state"}
MAX_LINES = 400
FORBIDDEN_OS = {"os", "subprocess", "winreg", "urllib", "threading"}
#: 用例层允许 import 的接口层**纯数据**（零 IO、零判断）。
UC_ALLOWED_IFACE = {"constants", "models"}
#: 门面允许 import 的**顶层模块**（其余一律不许：门面只做转发与注入）。
FACADE_ALLOWED_TOPLEVEL = {"__future__", "pathlib", "typing"}
#: 门面里不许出现的"动手"调用（出现 = 门面又长出一份实现）。
FACADE_ACTION_CALLS = {"open", "read_text", "write_text", "read_bytes", "write_bytes",
                       "replace", "rename", "unlink", "mkdir", "rmdir", "move", "copy2",
                       "stat", "disk_usage"}
#: 端口 Protocol 类名 → 适配器实现类名。
PORT_ADAPTERS = {
    "Roots": "RootsAdapter",
    "Files": "FilesAdapter",
    "Packing": "PackingAdapter",
    "Probes": "ProbesAdapter",
    "Archives": "ArchivesAdapter",
    "Bundles": "BundlesAdapter",
    "Environment": "EnvironmentAdapter",
    "Device": "DeviceAdapter",
    "Batches": "BatchesAdapter",
    "Concurrency": "ConcurrencyAdapter",
    "ClockPort": "ClockAdapter",
}
#: 门面必须继续提供的旧入口（12 个生产模块 + 14 个测试文件按名字取用）。
FACADE_EXPORTS = {
    "ADDON_DISABLED_DIR", "ASSET_GROUPS", "AssetResult", "BUNDLE_PATTERN",
    "BUNDLE_STALE_SECONDS", "CHUNK", "DLSSNR_MARKER", "DLSSNR_ORDER", "DLSSNR_TARGET",
    "DlssnrChoice", "FEED_BASELINE_SHA256", "FEED_BASELINE_SIZE", "FEED_KNOWN_GOOD_SIZES",
    "FEED_NAME", "INVENTORY_HASH_LIMIT", "MANIFEST_NAME", "MAX_HASH_BYTES", "NEW_NR_ENTRY",
    "Progress", "RETIRED_DIR", "RETIRED_NR_ADDONS", "RETIRED_NR_GLOB", "TMP_SUFFIX",
    "asset_report", "asset_roots", "baseline_mismatches", "baseline_summary",
    "dll_architectures", "dlssnr_marker_path", "ensure_all", "ensure_dlssnr", "ensure_file",
    "fetch_bundle", "group_root", "import_bundle", "inspect_assets_zip", "inventory_text",
    "iter_assets", "load_manifest", "manifest_entries", "missing_asset_groups",
    "read_dlssnr_marker", "repair_mismatched", "retire_stale_nr_addons", "runtime_inventory",
    "select_dlssnr_variant", "sha256_file", "stage_report", "variant_for_architectures",
    "variant_from_name", "write_dlssnr_marker",
}
#: 门面必须保留的私有兼容名（生产/测试按旧名取用的打桩点与工具函数）。
FACADE_PRIVATE = {
    "_ENSURE_ALL_LOCK", "_baseline_hint", "_decompress_parts", "_dlssnr_sources",
    "_ensure_all_locked", "_extract_bundle", "_install_plain_dll", "_installed_matches",
    "_is_dlssnr_item", "_log", "_marker_archs", "_sm_text", "_target_lock", "_tmp_path",
}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.py") if p.name != "__init__.py")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _abs_imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def _relative_froms(tree: ast.Module) -> list[tuple[int, str, set[str]]]:
    """(level, module, names)：from ...assets import packing as _p ⇒ (3, "assets", {"packing"})。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            out.append((node.level, node.module or "", {a.name for a in node.names}))
    return out


def _file_io_calls(tree: ast.Module) -> list[str]:
    """用例层里直接读写文件的写法（都该走端口）。"""
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None) or ""
            if name in {"open", "read_text", "write_text", "read_bytes", "write_bytes"}:
                hits.append(name)
    return hits


# ─────────────── ① 文件 ↔ 模块 ───────────────


def test_every_file_is_a_module():
    assert {p.stem for p in _py_files(IFACE)} == IFACE_MODULES, (
        "assets/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(IFACE)} - IFACE_MODULES,
           IFACE_MODULES - {p.stem for p in _py_files(IFACE)}))
    assert {p.stem for p in _py_files(UC)} == UC_MODULES, (
        "usecases/assets/ 的文件与分层表对不上：多出 %s，缺少 %s"
        % ({p.stem for p in _py_files(UC)} - UC_MODULES,
           UC_MODULES - {p.stem for p in _py_files(UC)}))


def test_no_file_grows_back_into_a_monolith():
    too_big = {}
    for path in list(_py_files(IFACE)) + list(_py_files(UC)) + [FACADE]:
        count = len(path.read_text(encoding="utf-8").splitlines())
        if count > MAX_LINES:
            too_big[path.name] = count
    assert not too_big, "超过 %d 行，应当继续拆分：%s" % (MAX_LINES, too_big)


# ─────────────── ② 红线：领域不摸 OS + 不直接读写文件 ───────────────


def test_usecases_do_not_touch_os():
    offenders = []
    for path in _py_files(UC):
        bad = _abs_imports(_tree(path)) & FORBIDDEN_OS
        if bad:
            offenders.append("%s: %s" % (path.name, sorted(bad)))
    assert not offenders, "用例层出现 OS 依赖（应当由端口提供）：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_read_or_write_files_directly():
    offenders = []
    for path in _py_files(UC):
        hits = _file_io_calls(_tree(path))
        if hits:
            offenders.append("%s: %s" % (path.name, sorted(set(hits))))
    assert not offenders, "用例层直接读写文件（应当由端口提供）：\n  " + "\n  ".join(offenders)


# ─────────────── ③ 依赖单向 ───────────────


def test_interface_does_not_import_upward():
    """接口层不许 import usecases / adapters / 门面（反向依赖 = 分层被踩穿）。"""
    offenders = []
    for path in _py_files(IFACE):
        for level, module, _names in _relative_froms(_tree(path)):
            if module in {"usecases", "adapters"}:
                offenders.append("%s: from %s" % (path.name, module))
        if "runtime_assets" in _abs_imports(_tree(path)):
            offenders.append("%s: import runtime_assets" % path.name)
    assert not offenders, "接口层反向依赖了上层：\n  " + "\n  ".join(offenders)


def test_usecases_do_not_import_adapters():
    offenders = []
    for path in _py_files(UC):
        for _level, module, _names in _relative_froms(_tree(path)):
            if module == "adapters":
                offenders.append("%s: from %s" % (path.name, module))
    assert not offenders, "用例层 import 了适配器（改用端口 Protocol）：\n  " + "\n  ".join(offenders)


def test_adapters_do_not_import_usecases():
    tree = _tree(adapters_module.__file__ if not isinstance(adapters_module.__file__, str)
                 else Path(adapters_module.__file__))
    for _level, module, _names in _relative_froms(tree):
        assert module != "usecases", "适配器反向依赖了用例层（接口不驱动用例）"


def test_usecases_only_touch_pure_interface_data():
    """用例层只许认识接口层的 constants / models（纯数据），其余一律走端口。"""
    offenders = []
    for path in _py_files(UC):
        for level, module, names in _relative_froms(_tree(path)):
            if module != "assets":
                continue
            if level != 3:
                offenders.append("%s: from ...assets (level=%d) %s" % (path.name, level, sorted(names)))
                continue
            extra = names - UC_ALLOWED_IFACE
            if extra:
                offenders.append("%s: from ...assets import %s" % (path.name, sorted(extra)))
    assert not offenders, "用例层 import 了接口层实现（只允许纯数据）：\n  " + "\n  ".join(offenders)


# ─────────────── ④ 端口与组合根 ───────────────


def test_every_port_method_is_implemented():
    missing = {}
    for protocol_name, adapter_name in PORT_ADAPTERS.items():
        protocol = getattr(ports_module, protocol_name)
        adapter = getattr(adapters_module, adapter_name)
        declared = {
            name for name in dir(protocol)
            if not name.startswith("_") and callable(getattr(protocol, name, None))
        }
        absent = sorted(name for name in declared if not hasattr(adapter(), name))
        if absent:
            missing["%s → %s" % (protocol_name, adapter_name)] = absent
    assert not missing, "这些端口方法没有实现（运行到一半才炸）：%s" % missing


def test_composition_root_injects_every_port():
    ports = adapters_module.build_ports()
    for attribute in ("roots", "files", "packing", "probes", "archives", "bundles",
                      "environment", "device", "batches", "concurrency", "clock"):
        assert getattr(ports, attribute, None) is not None, "组合根漏了端口：%s" % attribute


# ─────────────── ⑤ 门面不着地 ───────────────


def test_facade_does_not_hold_implementations():
    """门面只做 re-export / 转发 / 注入：不许 import 动作模块、不许自己读写文件。

    ⚠️ 判据走 AST 而不是"扫字面量"：那份 docstring 里为了解释设计要点会**提到**
    os.replace / lzma（2026-10-07 的那条教训说过，注释里引用写法会被自己的守护判红）。
    """
    tree = _tree(FACADE)
    offenders: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in FACADE_ALLOWED_TOPLEVEL:
                    offenders.append("import " + alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and (node.module or "").split(".")[0] not in FACADE_ALLOWED_TOPLEVEL:
                offenders.append("from " + str(node.module))
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "attr", None) or getattr(node.func, "id", None) or ""
            if name in FACADE_ACTION_CALLS:
                offenders.append("call " + name)
    assert not offenders, "门面里又长出了实现（应当转发到 assets/ 或 usecases/assets/）：%s" % offenders


def test_facade_wrappers_inject_ports():
    """每个编排 wrapper 都必须真的注入组合根，而不是自己动手。"""
    wrappers = ("ensure_all", "ensure_dlssnr", "fetch_bundle", "import_bundle",
                "repair_mismatched", "retire_stale_nr_addons", "baseline_mismatches",
                "asset_report", "select_dlssnr_variant")
    for name in wrappers:
        src = inspect.getsource(getattr(runtime_assets, name))
        assert "_build_ports()" in src, "%s 没有注入组合根" % name


# ─────────────── ⑥ 导出快照 ───────────────


def test_facade_export_snapshot():
    """公开入口一个都不能少（名字漂移 = 生产模块与测试的运行时 AttributeError）。"""
    exported = set(runtime_assets.__all__)
    assert exported == FACADE_EXPORTS, (
        "门面导出快照变了：多出 %s，缺少 %s"
        % (sorted(exported - FACADE_EXPORTS), sorted(FACADE_EXPORTS - exported)))
    for name in FACADE_PRIVATE:
        assert hasattr(runtime_assets, name), "门面丢了私有兼容名：%s" % name


def test_models_are_shared_pure_data():
    """AssetResult / DlssnrChoice 只有一个定义（接口层），三方共用同一个类对象。"""
    from endfieldmodcontroller.usecases.assets import dlssnr as uc_dlssnr

    assert runtime_assets.AssetResult is iface_models.AssetResult
    assert runtime_assets.DlssnrChoice is iface_models.DlssnrChoice
    assert uc_dlssnr.DlssnrChoice is iface_models.DlssnrChoice


def test_constants_have_a_single_source():
    """常量只在一处定义（接口层 constants.py），用例层读的是同一份对象。"""
    assert runtime_assets.ASSET_GROUPS is iface_constants.ASSET_GROUPS
    assert runtime_assets.DLSSNR_TARGET == iface_constants.DLSSNR_TARGET
    assert runtime_assets.RETIRED_NR_ADDONS is iface_constants.RETIRED_NR_ADDONS