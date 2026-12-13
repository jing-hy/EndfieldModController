# SPDX-License-Identifier: AGPL-3.0-only
r"""**中转 Mod 目录 = 本次真正生效的那个 EFMI 的 \`Mods\`**（唯一判据）。

为什么必须是一条铁律（2026-12-13 诊断包 `capture-20261209-180815`）：
    用户开了「使用内置 XXMI/EFMI」，启动被切到内置那份，可中转目录还钉在外部
    `D:\EFMI\Mods` —— 控制器把 Mod 铺进**外部** EFMI 的 Mods，游戏读的却是
    **内置** EFMI 的 Mods（几乎是空的）⇒ 用户看到的是「Mod 一个都不显示」，
    而手动用外部 XXMI 启动又一切正常。EFMI 只读自己根下的 `Mods`，
    两者只要不是同一个目录，Mod 就不可能进游戏。

    这条判据以前散在三处、而且**方向不一致**：
      * `autofill` 只做「内置 → 外部」单向跟随，且只认 `<XXMI>\EFMI\d3d11.dll`
        —— 用户的 EFMI 单独装在 `D:\EFMI`（`importer_folder` 指树外）时它**找不到**；
      * `ensure_efmi` 里那次对齐排在 `skip_online_check` 提前返回**之后**，
        EFMI 已是最新时永远走不到；
      * 校验只看「目录在不在」，不问「是不是生效那个 EFMI 的」。
    现在只有这一份，所有入口（加载 / 保存 / 启动 / 装 EFMI / 完整性）都调它。

层级：本模块只做**判断**（该对齐到哪、能不能安全对齐、文案怎么写），
读写与 XXMI 配置解析一律经 `ports`（见 `ports.py` 的 `Layout` 端口）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...messages import msg


def _norm(value: Any) -> str:
    """路径比较用的规范形（大小写不敏感 + 去掉尾部分隔符）。"""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return str(Path(text).resolve()).rstrip("\\/").casefold()
    except (OSError, ValueError):
        return text.replace("/", "\\").rstrip("\\").casefold()


def same_path(left: Any, right: Any) -> bool:
    """两个路径是不是同一个目录（大小写不敏感；解析失败退回字面比较）。"""
    if not str(left or "").strip() or not str(right or "").strip():
        return False
    return _norm(left) == _norm(right)


def _importer_folder(ports: Any, config: Any) -> Path | None:
    """XXMI 配置里**当前生效那个 importer** 的运行目录（读不到返回 None，不猜）。"""
    try:
        state = ports.layout.importer_folder(config)
    except Exception:  # noqa: BLE001 —— 读不到配置不是错误，退回下一档判据
        return None
    folder = state.get("path") if isinstance(state, dict) else None
    return Path(folder) if folder is not None else None


def builtin_efmi_dir(ports: Any, config: Any) -> Path | None:
    """**内置那份** EFMI 根目录（内置 XXMI 没装就返回 None）。"""
    builtin = ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)
    return (Path(builtin).parent.parent.parent / "EFMI") if builtin is not None else None


def effective_efmi_dir(ports: Any, config: Any) -> Path | None:
    r"""**本次启动真正生效**的那个 EFMI 根目录（找不到返回 None）。

    「开关、启动器、EFMI、中转目录四者同源」这条铁律的**唯一判据**就在这里，顺序与
    `usecases/config/paths.xxmi_launcher_path`（选哪个启动器）逐条对齐：

      ① `use_builtin_runtime` 开着、且内置那份在 ⇒ 生效的就是**内置**；
         ⚠️ 此时**绝不能再去看 `importer_folder`**：配置里那份是用户之前用外部时留下的
         旧值，读它就会得出"外部还生效"的结论 —— 这正是 2026-12-13 现场的前半段
         （开内置 + 中转钉在外部 ⇒ Mod 铺一处、游戏读另一处）。
      ② 开关关着 ⇒ 看 XXMI 配置的 `Importers.<active>.Importer.importer_folder`
         —— 这是 XXMI 真正会去注入 `d3d11.dll`、并读写 `d3dx.ini` 的目录
         （`D:\XXMI` + `D:\EFMI` 这种分装也认，比"只看 `<XXMI>\EFMI`"准）；
      ③ 读不到 importer 配置 ⇒ 从启动器往上找 `EFMI\`（`AppConfig.efmi_dir` 老判据）；
      ④ 开关开着但内置那份**还没装** ⇒ 启动会落到字段里的外部 launcher（`xxmi_launcher_path`
         的回落顺序），这里跟着走同一条回落，别提前"落到内置"。
    """
    builtin_ready = builtin_efmi_dir(ports, config)
    # 「自动管理路径」开着时同样是「以内置为准」（两条判据都在 `paths.autopath_enabled`）。
    from .paths import autopath_enabled

    use_builtin = autopath_enabled(config) or bool(getattr(config, "use_builtin_runtime", True))
    if use_builtin and builtin_ready is not None:
        return builtin_ready
    imported = _importer_folder(ports, config)
    if imported is not None:
        return imported
    try:
        fallback = config.efmi_dir
    except Exception:  # noqa: BLE001
        fallback = None
    if fallback is not None:
        return Path(fallback)
    return builtin_ready if use_builtin else None


def effective_staging_dir(ports: Any, config: Any) -> Path | None:
    """**中转目录应该是什么**：生效 EFMI 的 `Mods`（生效 EFMI 找不到时返回 None）。"""
    efmi = effective_efmi_dir(ports, config)
    return (Path(efmi) / "Mods") if efmi is not None else None


def stored_staging_path(config: Any) -> Path | None:
    """配置里**当前存着**的中转目录（空值返回 None，不参与比较）。"""
    value = str(getattr(config, "staging_mods_dir", "") or "").strip()
    if not value:
        return None
    try:
        return Path(config.resolve_path(value))
    except (OSError, ValueError):
        return None


def mismatch_reason(ports: Any, config: Any) -> str:
    r"""中转目录与生效 EFMI **不是同一个**时的原因（空串 = 一致或无从判断）。

    只回答"哪里对不上"，**不动任何东西**。文案是给用户看的：说清后果与怎么改。
    """
    wanted = effective_staging_dir(ports, config)
    if wanted is None:
        return ""
    current = stored_staging_path(config)
    if current is None:
        # 空值 = 自动（`normalize_blank_paths` 会补成默认），不算不一致
        return ""
    if same_path(current, wanted):
        return ""
    return msg("config.staging_efmi_mismatch", current=current, wanted=wanted)


def align_staging(ports: Any, config: Any) -> dict[str, Any]:
    """把中转目录**对齐到生效 EFMI 的 `Mods`**（幂等；不能安全对齐时如实拒绝）。

    返回 `{"changed", "before", "after", "message", "blocked"}`：
      * `changed=True`：真的改写了 `config.staging_mods_dir`（调用方负责落盘）；
      * `blocked=True`：**不许自动改**（新目录与 Mod 库重叠 / 生效 EFMI 找不到），
        调用方应当把它当启动前错误处理，而不是静默继续。

    ⚠️ **为什么撞库必须拒绝**（用户 2026-10-01 硬规则「任何情况都不要动用户的 mod 库」）：
    中转目录就是 EFMI 的 `Mods`，清理它是无条件 `rmtree`。若新目录与库相同/互相嵌套，
    自动"对齐"等于把库搬到别处或让下一次启动删库 —— 宁可拦住让用户自己决定。
    """
    wanted = effective_staging_dir(ports, config)
    result: dict[str, Any] = {
        "changed": False,
        "blocked": False,
        "before": str(getattr(config, "staging_mods_dir", "") or ""),
        "after": str(getattr(config, "staging_mods_dir", "") or ""),
        "message": "",
    }
    if wanted is None:
        result["blocked"] = True
        result["message"] = msg("config.staging_efmi_unknown")
        return result
    current = stored_staging_path(config)
    if current is not None and same_path(current, wanted):
        result["after"] = str(wanted)
        return result
    # 新目录不许与用户的 Mod 库重叠（只拦，不动库）
    try:
        library = Path(config.library_path)
    except (OSError, ValueError):
        library = None
    if library is not None:
        conflict = ports.files.library_conflict(library, wanted)
        if conflict:
            result["blocked"] = True
            result["message"] = msg("config.staging_efmi_library_conflict",
                                    conflict=conflict, wanted=wanted)
            return result
    new_value = config.store_path(wanted)
    config.staging_mods_dir = new_value
    result["changed"] = True
    result["after"] = new_value
    result["message"] = msg("config.staging_efmi_aligned",
                            before=result["before"] or msg("config.staging_efmi_empty"),
                            after=new_value)
    return result


def staging_auto_value(ports: Any, config: Any) -> str:
    """设置页要**显示**的中转目录（开关开着时由程序决定，不该显示旧值）。"""
    wanted = effective_staging_dir(ports, config)
    if wanted is None:
        return str(getattr(config, "staging_mods_dir", "") or "")
    return str(wanted)


def auto_staging(ports: Any, config: Any) -> Path:
    r"""**给界面 / 「打开目录」用的**中转目录。

    先算派生值（生效 EFMI 的 `Mods`），算不出来才退回配置里的字段值 ——
    两者不一致时**以派生为准**：界面上显示的必须是游戏真正读取的那个目录，
    否则用户点「打开」看到的是一份 Mod、游戏加载的却是另一份（2026-12-13 现场）。
    """
    derived = staging_auto_value(ports, config)
    if derived:
        return Path(derived)
    try:
        return Path(config.staging_mods_path)
    except Exception:  # noqa: BLE001 —— 派生失败不该让界面/打开目录整体挂掉
        return Path("")
