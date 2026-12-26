# SPDX-License-Identifier: AGPL-3.0-only
"""XXMI 侧配置读写：可用性、游戏目录、额外库、注入状态。"""
from __future__ import annotations
import json
import shutil
from pathlib import Path
from typing import Any, Callable

from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import fs as _fs
from . import signing as _signing
from . import state as _state
from . import procs as _procs

def dlss5_injection_status(config: AppConfig) -> dict[str, Any]:
    """当前 DLSS5/第一人称注入状态，供 UI 与自检使用。"""
    launcher = config.xxmi_launcher_path
    status: dict[str, Any] = {
        "xxmi_launcher": str(launcher) if launcher else "",
        "dlss5_dir": str(config.dlss5_path),
        "dlss5_dll": str(config.dlss5_dll_path),
        "dlss5_dll_exists": config.dlss5_dll_path.is_file(),
        "enhancer_addon_exists": config.dlss5_enhancer_addon_path.is_file(),
        "efmi_dll": str(config.efmi_dll_path or ""),
        "config_path": "",
        "extra_libraries": "",
        "enabled": False,
        "has_dlss5": False,
    }
    if launcher is None:
        return status
    config_path = reshade_integration.xxmi_config_path(launcher)
    if config_path is None:
        return status
    status["config_path"] = str(config_path)
    try:
        data = _fs._read_json_dict(config_path)
        importers = data.get("Importers") if isinstance(data.get("Importers"), dict) else {}
        efmi = importers.get("EFMI") if isinstance(importers.get("EFMI"), dict) else {}
        importer = efmi.get("Importer") if isinstance(efmi.get("Importer"), dict) else {}
        security = data.get("Security") if isinstance(data.get("Security"), dict) else {}
        libs = str(importer.get("extra_libraries") or "")
        status["extra_libraries"] = libs
        # ⚠️ **签名也要带出来**（2026-10-06 加）：XXMI 靠 `extra_libraries_signature`
        # 判断注入库有没有被人动过，改坏了它会弹 Reset/Keep（点了 Reset 注入列表就空了）。
        # 以前这个 dict 只给"条数"，于是 `injecttrace` 里读签名长度**恒为 0**，
        # 时间线上那条判据等于没有（反馈者 1.0.15 的包里实测：jsonl 里 sig=0，
        # 而 summary 另一段却读出 140 —— 同一份文件两个结论）。
        status["extra_libraries_signature"] = str(importer.get("extra_libraries_signature") or "")
        status["user_signature"] = str(security.get("user_signature") or "")
        status["enabled"] = bool(importer.get("extra_libraries_enabled")) and bool(libs.strip())
        status["has_dlss5"] = str(config.dlss5_dll_path).lower() in libs.lower()
    except Exception as exc:  # noqa: BLE001
        status["error"] = str(exc)
    return status


def ensure_xxmi_available(config: AppConfig) -> dict[str, Any]:
    """确保有一个能用的 XXMI Launcher：留空 → 找内置；内置没有 → **自动下载安装**。

    用户 2026-10-01 原话：「显示 xxmi 找不到卡死，**xxmi 如果留空应该就找内置正常会放的
    地方，没有就下载**」。以前 `xxmi_launcher` 一边是空就直接抛
    「没有配置可用的 XXMI Launcher 路径」，用户既看不懂、也不知道该去哪装 —— 而内置那份
    本来就是我们自己负责装的东西，没有理由让他去手填路径。
    """
    path = config.xxmi_launcher_path
    if path is not None and Path(path).is_file():
        return {"ok": True, "path": str(path), "installed": False, "changed": False}

    if not getattr(config, "use_builtin_runtime", True):
        return {
            "ok": False,
            "path": "",
            "installed": False,
            "changed": False,
            "message": msg("launch.xxmi_unavailable_builtin_off"),
        }

    from .. import runtime_deps

    try:
        result = runtime_deps.ensure_xxmi(config)
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "path": "",
            "installed": False,
            "changed": False,
            "message": msg("launch.xxmi_builtin_download_failed", error=exc),
        }

    status = str(getattr(result, "status", "") or "")
    if status in ("update_available", "error", "missing", "missing_source"):
        return {
            "ok": False,
            "path": "",
            "installed": False,
            "changed": False,
            "message": str(getattr(result, "message", "") or msg("launch.xxmi_builtin_exe_missing")),
        }

    path = config.xxmi_launcher_path
    if path is None or not Path(path).is_file():
        return {
            "ok": False,
            "path": "",
            "installed": False,
            "changed": False,
            "message": msg("launch.xxmi_builtin_exe_missing"),
        }
    return {
        "ok": True,
        "path": str(path),
        "installed": True,
        "changed": True,
        "message": msg("launch.xxmi_builtin_installed", path=path),
        "version": str(getattr(result, "version", "") or ""),
    }


def configure_xxmi_extra_libraries(config: AppConfig) -> dict[str, Any]:
    """Add the ReShade DLL to XXMI's EFMI extra_libraries list.

    XXMI validates this setting with a local signature.  The function writes the
    JSON and creates a backup; the first launch may show XXMI's own
    "unsecure setting" prompt where the user can choose Keep once.
    """
    launcher = config.xxmi_launcher_path
    if launcher is None or not launcher.is_file():
        raise _errors.LaunchError("XXMI Launcher path is not configured")
    reshade_dll = config.reshade_dll_path
    if reshade_dll is None or not reshade_dll.is_file():
        raise _errors.LaunchError("ReShade DLL path is not configured")
    config_path = reshade_integration.xxmi_config_path(launcher)
    if config_path is None:
        raise _errors.LaunchError("XXMI Launcher Config.json was not found next to XXMI Launcher")
    try:
        data = _fs._read_json_dict(config_path)
    except (OSError, ValueError) as exc:
        raise _errors.LaunchError(msg("launch.xxmi_config_read_failed", error=exc)) from exc
    importer = _fs._ensure_dict_path(data, "Importers", "EFMI", "Importer")
    # ⚠️ 先把**已经不存在的路径**剔掉再写：这里以前只追加、从不清理，于是程序目录
    # 改名/搬家之后，注入库里会一直躺着旧位置的死路径（XXMI 会去加载一个不存在的 DLL，
    # 而注入列表里的死项还会参与签名）。与「一键启动」的全量重写互为兜底。
    existing = [line.strip() for line in str(importer.get("extra_libraries") or "").splitlines() if line.strip()]
    dropped = [item for item in existing if not Path(item).is_file()]
    existing = [item for item in existing if Path(item).is_file()]
    if dropped:
        _state._append_log(config, f"XXMI 注入库清理掉 {len(dropped)} 条已不存在的路径: {dropped}")
    reshade_path = str(reshade_dll)
    if reshade_path not in existing:
        existing.append(reshade_path)
    importer["extra_libraries_enabled"] = True
    importer["extra_libraries"] = "\n".join(existing)
    importer["extra_libraries_signature"] = _signing.sign_xxmi_setting(
        config_path, importer["extra_libraries"])
    backup = config_path.with_suffix(config_path.suffix + ".mc.bak")
    try:
        if not backup.exists():
            shutil.copy2(config_path, backup)
        _fs._write_json_atomic(config_path, data, indent=4)
    except OSError as exc:
        raise _errors.LaunchError(msg("launch.xxmi_config_write_failed", error=exc)) from exc
    # 顺便告诉 XXMI 游戏装在哪 —— 否则它界面里不会出现终末地的启动按钮（2026-09-29 实测）
    game_folder = ensure_xxmi_game_folder(config)
    return {
        "config_path": str(config_path),
        "backup": str(backup),
        "extra_libraries": reshade_path,
        "game_folder": game_folder.get("message", ""),
    }


def ensure_xxmi_game_folder(config: AppConfig, *, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把游戏目录写进 XXMI 配置的 `Importers.EFMI.Importer.game_folder`。

    **不做这件事，XXMI 界面里就不会出现终末地的启动按钮** —— 实测空环境下该字段是空
    字符串（2026-09-29），XXMI 既搜不到游戏、也没人告诉它路径，于是"没有启动按钮"。
    顺带把 `Launcher.active_importer` 设为 `EFMI`（本方案跑的就是 EFMI / 服装 Mod）。
    以及 **`Launcher.enabled_importers`**（XXMI 界面只显示"已启用"的 importer，
    这个列表为空时连启动按钮都不出现，而且 XXMI 启动后还会把 active_importer 重置回
    `"XXMI"` —— 2026-09-29 对照两份配置才定位到）。

    **2026-10-01 修的两处**（一份真实诊断包暴露）：
    * 定位不到游戏目录时**原先完全静默**（调用方连 message 都不记）→ 用户与排查者都
      看不到"为什么 XXMI 里没有启动按钮"；现在失败会写日志并且 message 交给调用方
      放进自检 warnings。
    * 定位成功后**把 `config.game_exe` 回填**（仅当它原本为空 —— 不覆盖用户设置），
      这样后续所有 `detect_game_dir` 直接命中，不必再扫盘/依赖 XXMI 配置。
    """
    def _log(message: str) -> None:
        """可选日志回调（launcher 里没有全局 _log，就地包一层，失败静默）。"""
        if log is None:
            return
        try:
            log(message)
        except Exception:  # noqa: BLE001
            pass

    launcher_path = config.xxmi_launcher_path
    if launcher_path is None:
        message = "未配置 XXMI Launcher，跳过「让 XXMI 指向游戏目录」"
        _log(f"XXMI 游戏目录: {message}")
        return {"ok": False, "changed": False, "message": message}
    # ⚠ **XXMI 正在跑的时候写配置等于白写**（2026-10-01 现场实证）：XXMI 退出时会把自己
    #   内存里的整份配置写回去（它的日志就是 `ApplicationEvents.Close` → `Saving config...`），
    #   我们在它运行期间写的 `game_folder` / `enabled_importers` / `active_importer`
    #   会被一并覆盖 —— 用户看到的现象是"重下 XXMI 之后终末地的启动按钮没了"。
    #   所以这里宁可**先不写**并说清怎么办，也不做这种看着成功、实际被冲掉的写入。
    if _procs.xxmi_process_running(config):
        message = ("XXMI 正开着 —— 它退出时会用自己内存里的状态覆盖配置文件，现在写也会被冲掉。"
                   "请先关掉 XXMI，再点一次「一键启动」（或「检查/修复完整性」）即可自动补好。")
        _log(f"WARN XXMI 游戏目录: {message}")
        return {"ok": False, "changed": False, "message": message, "xxmi_running": True}
    game_dir = reshade_integration.detect_game_dir(config)
    if game_dir is None:
        message = ("未定位到游戏目录，所以没能把游戏路径写进 XXMI 配置"
                   "（影响：XXMI 界面里可能不显示终末地的启动按钮）。"
                   "请到设置页把「游戏启动器」或「游戏 exe」填上，"
                   "或在 XXMI 里手动选一次游戏目录后重试。")
        _log(f"WARN XXMI 游戏目录: {message}")
        return {"ok": False, "changed": False, "message": message}
    # 反推/探测成功后回填 config.game_exe —— **只在原本为空时写**，绝不覆盖用户填的值
    # （2026-09-30 的 issue #4 就是"补齐流程覆盖了用户设置"造成的，这个坑不再踩）。
    exe = Path(game_dir) / "Endfield.exe"
    if exe.is_file() and not str(getattr(config, "game_exe", "") or "").strip():
        config.game_exe = str(exe)
        _log(f"XXMI 游戏目录: 已记住游戏位置 {exe}")
        try:
            config.save()
        except OSError:
            pass
    config_path = reshade_integration.xxmi_config_path(launcher_path)
    if config_path is None or not config_path.is_file():
        message = "找不到 XXMI 配置文件（它由 XXMI 首次运行时生成）"
        _log(f"WARN XXMI 游戏目录: {message}")
        return {"ok": False, "changed": False, "message": message}
    try:
        data = _fs._read_json_dict(config_path)
    except (OSError, ValueError) as exc:
        return {"ok": False, "changed": False,
            "message": msg("launch.xxmi_config_read_failed", error=exc)}

    changed: list[str] = []
    importer = _fs._ensure_dict_path(data, "Importers", "EFMI", "Importer")
    if str(importer.get("game_folder") or "") != str(game_dir):
        importer["game_folder"] = str(game_dir)
        changed.append("Importers.EFMI.Importer.game_folder")
    launcher_block = _fs._ensure_dict_path(data, "Launcher")
    if launcher_block.get("active_importer") != "EFMI":
        launcher_block["active_importer"] = "EFMI"
        changed.append("Launcher.active_importer")
    # **最关键的一项**：XXMI 界面只显示「已启用」的 importer —— 这个列表为空时，
    # 界面上根本不会出现终末地的启动按钮（2026-09-29 对照两份配置才发现：能用的那份是
    # `["EFMI"]`，失败的那份是 `[]`）。而且它为空时 XXMI 启动后还会把 active_importer
    # 重置回 `"XXMI"`，连我们写进去的值都保不住 —— 前两轮修了 dll 路径和 game_folder
    # 却仍然"没有启动按钮"，原因就在这里。
    enabled = launcher_block.get("enabled_importers")
    if not isinstance(enabled, list):
        enabled = []
    if "EFMI" not in enabled:
        launcher_block["enabled_importers"] = sorted({*enabled, "EFMI"})
        changed.append("Launcher.enabled_importers")
    # ★ 桌面快捷方式（2026-11-28 用户：「efmi 老是在桌面创建快捷方式」）。
    #   XXMI 的 `ModelImporterPackage.create_shortcut` 会按这个状态位给 EFMI 建一个
    #   「跳过启动器直接进游戏」的桌面快捷方式，而它的配置里**没有"不要创建"的开关**
    #   —— 只有 `shortcut_deployed` 这个标记。我们的注入链路走 XXMI 命令行直启
    #   （`--nogui --xxmi EFMI`），那个快捷方式对用户没用，所以这里把它固定成"已部署"，XXMI 就不会再建。
    if importer.get("shortcut_deployed") is not True:
        importer["shortcut_deployed"] = True
        changed.append("Importers.EFMI.Importer.shortcut_deployed")
    # ⚠️ 2026-11-29 用户：「清空加载器文件那个也去掉」—— 这里**不再清 `launcher_folder`**。
    #
    #   实测（诊断包 20261129-002057 + 本机两轮对照）清空拦不住 XXMI：它每次启动都会自己
    #   重新检测到 `D:\Hypergryph Launcher`，先弹一次「已找到官方启动器」等用户确认，
    #   再把这一项写回配置 —— 除了每次多一个弹窗，启动路径没有任何变化。
    #   现在游戏由「无界面直启」拉起（`build_launch_command` → `--nogui --xxmi EFMI`），
    #   不需要再靠改这项配置去绕官方启动器。
    if not changed:
        return {"ok": True, "changed": False, "game_dir": str(game_dir),
                "message": msg("launch.xxmi_already_pointed", name=game_dir.name)}
    try:
        _fs._write_json_atomic(config_path, data, indent=2)
    except OSError as exc:
        return {"ok": False, "changed": False,
            "message": msg("launch.xxmi_config_write_failed", error=exc)}
    # **写完必须回读校验**（2026-10-01 现场教训：写入"成功"但用户那头配置里还是空的 ——
    # 「重下 XXMI 之后终末地的启动按钮没了」。宁可当场报出来，也不要写了个寂寞）。
    try:
        back = _fs._read_json_dict(config_path)
        back_importers = back.get("Importers") if isinstance(back.get("Importers"), dict) else {}
        back_efmi = back_importers.get("EFMI") if isinstance(back_importers.get("EFMI"), dict) else {}
        back_importer = back_efmi.get("Importer") if isinstance(back_efmi.get("Importer"), dict) else {}
        back_launcher = back.get("Launcher") if isinstance(back.get("Launcher"), dict) else {}
        back_enabled = back_launcher.get("enabled_importers") or []
        if (str(back_importer.get("game_folder") or "") != str(game_dir)
                or back_launcher.get("active_importer") != "EFMI"
                or "EFMI" not in (back_enabled if isinstance(back_enabled, list) else [])):
            _log("WARN XXMI 游戏目录: 写进去的内容回读不一致（可能有 XXMI 实例正在运行并覆盖配置）")
            return {
                "ok": False,
                "changed": True,
                "game_dir": str(game_dir),
                "message": msg("launch.xxmi_config_write_unverified"),
            }
    except (OSError, ValueError) as exc:
        return {"ok": False, "changed": True,
            "message": msg("launch.xxmi_config_reread_failed", error=exc)}
    return {"ok": True, "changed": True, "game_dir": str(game_dir),
            "message": msg("launch.xxmi_pointed", fields=", ".join(changed))}


def restore_xxmi_extra_libraries(config: AppConfig) -> dict[str, Any]:
    launcher_path = config.xxmi_launcher_path
    if launcher_path is None:
        return {"ok": False, "message": "XXMI Launcher path is not configured"}
    config_path = reshade_integration.xxmi_config_path(launcher_path)
    if config_path is None:
        return {"ok": False, "message": "XXMI Launcher Config.json was not found"}
    backup = config_path.with_suffix(config_path.suffix + ".mc.bak")
    if not backup.is_file():
        return {"ok": False, "message": "no XXMI config backup found"}
    try:
        shutil.copy2(backup, config_path)
    except OSError as exc:
        return {"ok": False, "message": msg("launch.xxmi_config_write_failed", error=exc)}
    return {"ok": True, "config_path": str(config_path), "backup": str(backup)}
