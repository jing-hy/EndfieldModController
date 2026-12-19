# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**加载顺序**：从磁盘到内存要按什么次序做什么，只写在這一处。

为什么单列（2026-12-08 v2 重构 · 卡「配置与路径」）：这段顺序原先是一个 120 行的 classmethod，
里面既有 IO、又有六个一次性迁移、又有数据根自愈、又有回填与落盘。顺序错一步的后果都很具体：

* **迁移必须排在 autofill 之前**（`_relocate_stale_paths` 把旧根的绝对路径改回相对路径之后，
  autofill 的「是否内置 staging」判断才得出正确结论）；
* **迁移/回填之后才落盘**，且落盘失败只记不抛（配置目录只读不该让程序起不来）；
* **加载完成后必须清掉「有未落盘改动」标记** —— 上面这些迁移/补齐都会走 `__setattr__` 把标记
  置为 True，可那**不是用户的改动**；不清掉的话 `api.config` 的脏保护会永久生效，
  「用户在设置页改了配置、运行中的进程能即时读到」这个能力就丢了。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出（含 2026-10-01「窗口要等到 9.8 秒
才可见」那次 deep=True 的教训）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config_paths import data_root_of
from . import autofill as _autofill
from . import migrate as _migrate
from . import paths as _paths_view
from . import persist as _persist
from . import relocate as _relocate


def _new_default(cls: type, ports: Any, path: Path) -> Any:
    """没有配置文件（或配置读坏了）时造一份新的：内嵌路径补齐 + 落盘。

    `hotkey_default_applied = True`：新配置天然就是新默认，无需迁移。
    """
    config = cls()
    config._config_path = str(path)
    config.data_root = data_root_of(path)   # 记下这一版的数据根，下次搬家才对得上
    config.hotkey_default_applied = True   # 新配置天然就是新默认，无需迁移
    _migrate.apply_gpu_defaults(ports, config)   # 按显卡支持范围定 DLSS5 默认（读注册表，毫秒级）
    _autofill.autofill(ports, config, deep=False)   # 只填内嵌路径（毫秒级）；全盘探测交给后台预热
    _persist.safe_save(ports, config, path)
    return config


def load(cls: type, path: Path, ports: Any) -> Any:
    """读盘 → 过滤 → 迁移链 → 数据根自愈 → 回填/补齐 → 落盘 → 清脏标记。

    顺序就是本函数的调用顺序，改之前先读模块 docstring 里那三条后果。
    默认路径由调用方解析（门面知道「没传 path」该用哪份），本模块只负责顺序与判断。
    """
    path = Path(path)
    if not ports.files.is_file(path):
        return _new_default(cls, ports, path)
    try:
        # ⚠️ **编码必须容错**（2026-10-04 修）：Windows 用户用记事本「另存为 ANSI」
        # （GBK）改 config.json 是常见操作，而 `read_text(encoding="utf-8")` 抛的是
        # `UnicodeDecodeError` —— **既不是 OSError 也不是 JSONDecodeError**，于是下面
        # 那条「隔离 + 重建默认配置」的自愈分支**完全走不到**，异常直接冒到
        # `AppConfig.load()` 外面（`api/__init__.py` 构造 API 时没有 try）⇒ **程序起不来**。
        # 编码容错的唯一实现在 `fsutil.read_text_tolerant`（core.read_text 也转调它）。
        data = _persist.read_payload(ports, path)
    except (OSError, ValueError):
        ports.files.quarantine(path)
        return _new_default(cls, ports, path)
    known = {f.name for f in cls.__dataclass_fields__.values() if not f.name.startswith("_")}
    # 合法 JSON 也可能是数组/字符串/数字，`data.items()` 会直接 AttributeError
    # 把整个启动搞崩（2026-10-01 修：实测 json.loads("[1,2]") 成功但 .items() 抛错）。
    if not isinstance(data, dict):
        ports.files.quarantine(path)
        data = {}
    filtered = {k: v for k, v in data.items() if k in known}
    config = cls(**filtered)
    config._config_path = str(path)

    # 主题 / 强调色 / NSFW / 语言四组取值白名单（理由见 migrate.apply_value_whitelists）
    _migrate.apply_value_whitelists(config)
    migrated = False
    if _migrate.apply_hotkey_default(config):
        migrated = True
    if _migrate.apply_efmi_dll_order(config):
        migrated = True
    # 乳摇改走「XXMI 注入库」（2026-12-02 用户拍板「切割」；一次性迁移）
    if _migrate.apply_secondary_motion_policy(ports, config):
        migrated = True
    # 同一次加载里顺手按显卡代次定 DLSS5 的默认（非 50 系 → 关）
    if _migrate.apply_gpu_defaults(ports, config):
        migrated = True
    # **数据根自愈**（2026-10-02 群反馈）：程序目录被改名/搬走后，配置里残留的
    # 「旧数据根绝对路径」会让设置页一直显示旧目录、还会在旧位置重建空目录树
    # （见 relocate.relocate_stale_paths 的注释）。必须排在 autofill 之前 —— 那些路径
    # 先变回相对路径，autofill 的「是否内置 staging」判断才会得出正确结论。
    relocated = _relocate.relocate_stale_paths(ports, config, path)
    if relocated:
        config._relocated = relocated
        migrated = True
    base_now = data_root_of(path)
    if str(config.data_root or "").strip() != base_now:
        config.data_root = base_now
        migrated = True
    # 「留空 = 自动」的字段被清空过 → 补回默认值（空串会被解析成数据根本身）
    if _autofill.normalize_blank_paths(config):
        migrated = True
    # 关键路径留空时按工作区内的内嵌组件补齐并落盘：
    # 这样把 config.json 整个删掉，一键启动依然能自建出完整可用配置。
    # **必须 deep=False**：默认的 deep=True 会扫遍所有盘符找 XXMI/乳摇/官方启动器/
    # migoto loader —— 实测这一行让「config 已存在」的加载路径多花 6.93 秒，
    # 而从零分支反而是快的，正好造成「从零启动慢、之后快」的错觉
    # （2026-10-01 实测定位：窗口要等到 9.8 秒才可见）。缺的字段交给后台预热补。
    autofilled = _autofill.autofill(ports, config, deep=False)
    # ★ 2026-12-13「自动管理路径」开着 ⇒ **每次加载都把路径覆盖成程序算的那份**。
    #   放在 autofill 之后：那时内置布局已经就位，且不会被随后的 autofill 写回外部路径；
    #   没有这个字段锁的用户（`auto_manage_paths=False`）行为一个字不变。
    if _paths_view.autopath_enabled(config) and config.apply_autopath():
        migrated = True
    if autofilled or migrated:
        _persist.safe_save(ports, config, path)
    # ⚠️ **加载完成后必须清掉「有未落盘改动」标记**（2026-10-06 实测暴露）：
    #    上面这些迁移/补齐都会走 `__setattr__` 把标记置为 True，可那**不是用户的改动**，
    #    而是「从磁盘读出来再补齐」的结果。若不清掉，`api.config` 的脏保护会**永久生效**
    #    ⇒「用户在设置页改了配置、运行中的进程能即时读到」这个能力就丢了
    #    —— 那正是那个 property 存在的理由。
    #    若上面没有执行 `save()`（无迁移），此刻内存与磁盘本来就一致，清掉同样正确。
    object.__setattr__(config, "_has_unsaved_changes", False)
    return config

