# SPDX-License-Identifier: AGPL-3.0-only
"""动手之前先把事实查清：游戏目录在哪、用什么渲染 API、已经装了 ReShade 没有。

三条路径的顺序是**实测出来的**，不是拍的（每一处注释都写着是哪次现场）：

* 配置里的 `game_exe` → XXMI 生效目录（`prefer_actual`）→ 官方启动器推断 →
  XXMI 配置里各 importer 的 `game_folder` → XXMI 启动日志 → 兜底扫盘；
* 渲染 API 先看 `Player.log` 的 `Forcing GfxDevice`（明确选中），再看 ReShade 日志里
  `CreateDevice` 的先后 —— 辅助 Vulkan 子系统会在 DX11 下也初始化，不能反着判。

⚠️ `allow_scan=False` 时**绝不扫盘**：界面刷新（`get_state`）走的就是这条路，
扫盘会把 GUI 线程冻住（2026-10-01 实测窗口白屏 18 秒）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ...reshade import constants as _c


def xxmi_config_path(ports, launcher: Path) -> Path | None:
    return ports.layout.xxmi_config_path(launcher)


def same_dir(ports, a: Path, b: Path) -> bool:
    """两个路径是不是同一个目录（大小写不敏感；取不到真实路径就退回字面比较）。"""
    try:
        return (ports.environment.norm_case(str(Path(a).resolve()))
                == ports.environment.norm_case(str(Path(b).resolve())))
    except OSError:
        return ports.environment.norm_case(str(a)) == ports.environment.norm_case(str(b))


def game_dir_from_xxmi_log(ports, launcher: Path, config_path: Path | None = None) -> Path | None:
    r"""从 `XXMI Launcher Log.txt` 里捞游戏目录（XP 那台机器游戏在 W 盘时救过场）。

    只要用户用 XXMI 启动过一次游戏，日志里就会留下
    `Successfully injected DLL to process Endfield.exe (PID: …)` 或
    `exe_path=WindowsPath('…/Endfield Game/Endfield.exe')` —— 直接解析出路径，
    **不必依赖配置里的 `game_folder`，也不必全盘扫描**。只读日志末尾 256 KB；
    路径必须真实存在才采用。
    """
    for log_path in ports.layout.xxmi_log_candidates(launcher, config_path):
        if not ports.files.is_file(log_path):
            continue
        try:
            text = ports.files.read_tail(log_path, 262_144).decode("utf-8", errors="replace")
        except OSError:
            continue
        for match in reversed(_c.GAME_EXE_PATH_RE.findall(text)):
            candidate = Path(match)
            if ports.files.is_file(candidate):
                return candidate.parent
    return None


def xxmi_effective_game_dir(ports, config: Any, *, deep: bool = True) -> Path | None:
    """**XXMI 那边真正生效的游戏目录** —— 比 `config.game_exe` 更接近事实。

    为什么要有（2026-10-04 反馈者现场）：他机器上至少三份游戏安装，`config.game_exe` 指向
    官方启动器那份（`D:\\Hypergryph Launcher\\games\\Arknights Endfield`），而 XXMI 实际启动并
    注入的是 `E:\\新建文件夹\\Arknights Endfield`。`detect_game_dir()` 原来第一步就
    `return game_exe.parent` ⇒ **永远走不到 XXMI 的 `game_folder`** ⇒ 净化、备份、文件守护、
    ngx 运行库部署**整段都打在另一份安装上**，而"游戏目录"这个词在 30 多个调用点里被当成事实。

    判据顺序（都是**纯文件读取**，不开子进程）：
      ① 各 importer 的 `game_folder`：本身带 `Endfield.exe` 的先用；
      ② 它是个"搜索根"时（反馈者那台是 `E:/`），在**根下有限层数**里找含 `Endfield.exe` 的目录
         （`deep=False` 时不做这一步 —— GUI 线程要快）；
      ③ 都没有 ⇒ XXMI 自己的启动日志（`game_dir_from_xxmi_log`，它每次注入都会记真实路径）。
    """
    launcher = config.xxmi_launcher_path
    if launcher is None:
        return None
    # ⚠️ 只在**用户显式配置了 XXMI 路径**时才把它当"另一份事实"：`xxmi_launcher` 留空时
    #    `xxmi_launcher_path` 会回退到**内置那份**，而那份的 `game_folder` 本来就是我们自己
    #    写进去的 —— 读它得不到任何新信息，却会让"没有外部 XXMI 的环境"（例如测试）指到
    #    真实机器上的目录去（2026-10-04 实测：5 个既有测试因此变红）。
    if not str(getattr(config, "xxmi_launcher", "") or "").strip():
        return None
    config_path = xxmi_config_path(ports, launcher)
    data: dict = {}
    if config_path is not None and ports.files.is_file(config_path):
        try:
            loaded = json.loads(ports.files.read_text(config_path, encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {}
    if data:
        importers = data.get("Importers") if isinstance(data.get("Importers"), dict) else {}
        active = str((data.get("Launcher") or {}).get("active_importer") or "")
        order = ([active] if active else []) + [name for name in importers if name != active]
        for name in order:
            block = importers.get(name)
            if not isinstance(block, dict):
                continue
            importer = block.get("Importer") or {}
            folder = importer.get("game_folder")
            if not folder:
                continue
            root = Path(str(folder))
            if not ports.files.is_dir(root):
                continue
            if ports.files.is_file(root / "Endfield.exe"):
                return root
            if not deep:
                continue
            found = ports.layout.find_endfield_dir_below(root, max_depth=3, budget=400)
            if found is not None:
                return found
    return game_dir_from_xxmi_log(ports, launcher, config_path)


def detect_game_dir(ports, config: Any, *, allow_scan: bool = True,
                    prefer_actual: bool = False) -> Path | None:
    """游戏目录（默认 `config.game_exe` 优先）。

    `prefer_actual=True`（2026-10-04 加）时**先认"XXMI 实际启动的那份"**
    （`xxmi_effective_game_dir`），再退回 `config.game_exe`；两者不一致会写一条 WARN 日志留痕。

    ⚠️ 为什么默认**不**这么做：这个函数有 30 多个调用点，绝大多数是**只读探测**；改掉全局优先级
    会连带改掉它们的行为（2026-10-04 实测：13 个既有测试立刻变红，那些测试代表的是既有契约）。
    所以"以实际在玩的那份为准"只交给**真会动手改游戏目录**的调用方按需开启
    （净化 / 文件守护 / 运行库部署），语义变更可控、可回退。
    """
    configured_dir: Path | None = None
    game_exe = config.game_exe_path
    if game_exe is not None and ports.files.is_file(game_exe):
        configured_dir = game_exe.parent

    if prefer_actual:
        # ⓪ **XXMI 生效目录优先**：真正启动并注入游戏的是 XXMI，它的答案比"我们按官方启动器
        #    推断出来的 game_exe"更接近事实。反馈者那台就是如此：config 指向 D 盘那份，而
        #    XXMI 实际跑 `E:\\新建文件夹\\Arknights Endfield` ⇒ 净化 / 文件守护 / 运行库部署
        #    全打在另一份安装上，而且**不留任何痕迹**（所以这里必须记一条日志）。
        actual = xxmi_effective_game_dir(ports, config, deep=allow_scan)
        if actual is not None:
            if configured_dir is not None and not same_dir(ports, actual, configured_dir):
                try:
                    ports.observe.warn(
                        config,
                        "游戏目录以 XXMI 生效目录为准（与 config.game_exe 不一致）",
                        category="launch", level="WARN",
                        configured=str(configured_dir), actual=str(actual))
                except Exception:  # noqa: BLE001 - 留痕失败不该影响探测
                    pass
            return actual

    if configured_dir is not None:
        return configured_dir

    # ② 从**官方启动器路径**推断 `<启动器根>/games/<游戏目录>`。
    #    空环境里往往是这种情况：`official_launcher` 有值、`game_exe` 为空，而这里以前
    #    没有这一步，于是只能靠全盘扫描兜底（在 exe 里可能失败、或被缓存成空）→
    #    「未定位到游戏目录」→ 连带 XXMI 的 `game_folder` 写不进去、sbm 检查也报
    #    「注入不完整」（2026-09-29 定位：这两个现象其实是同一个根因）。
    launcher_hint = str(getattr(config, "official_launcher", "") or "").strip()
    if launcher_hint:
        try:
            root = config.resolve_path(launcher_hint).parent
        except Exception:  # noqa: BLE001
            root = None
        if root is not None:
            for games_name in ("games", "Games"):
                games_dir = root / games_name
                if not ports.files.is_dir(games_dir):
                    continue
                try:
                    children = ports.files.list_dir(games_dir)
                except OSError:
                    continue
                for child in children:
                    if ports.files.is_dir(child) and ports.files.is_file(child / "Endfield.exe"):
                        return child

    launcher = config.xxmi_launcher_path
    if launcher is None:
        return None
    config_path = xxmi_config_path(ports, launcher)
    data: dict = {}
    if config_path is not None:
        try:
            loaded = json.loads(ports.files.read_text(config_path, encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {}
    # ③ **遍历所有 importer 的 game_folder**（2026-10-01 修）：原先只读 EFMI 一家 ——
    #    用户换过 importer、或只有别的 importer 配过游戏目录时，这里就整体读不到，
    #    于是"未定位到游戏目录"→ XXMI 的 game_folder/active_importer/enabled_importers
    #    三个字段全都写不进去（一份真实诊断包里 `active_importer: None` 就是这么来的）。
    #    顺序：`Launcher.active_importer` 指向的那个优先，然后其余 importer；
    #    带 `Endfield.exe` 的目录优先，只有目录（没 exe）的作为兜底。
    if data:
        importers = data.get("Importers") if isinstance(data.get("Importers"), dict) else {}
        active = str((data.get("Launcher") or {}).get("active_importer") or "")
        order = ([active] if active else []) + [name for name in importers if name != active]
        fallback: Path | None = None
        for name in order:
            block = importers.get(name)
            if not isinstance(block, dict):
                continue
            folder = (block.get("Importer") or {}).get("game_folder")
            if not folder:
                continue
            path = Path(str(folder))
            if not ports.files.is_dir(path):
                continue
            if ports.files.is_file(path / "Endfield.exe"):
                return path
            if fallback is None:
                fallback = path
        if fallback is not None:
            return fallback
    # ③.5 **从 XXMI 自己的启动日志里捞真实路径**（2026-10-01 加）：XXMI 每次注入都会记
    #     `Successfully injected DLL to process Endfield.exe … ` 与
    #     `exe_path=WindowsPath('…/Endfield Game/Endfield.exe')` —— 只要用户用它启动过一次
    #     （哪怕配置里的 game_folder 是空的），日志里就有真路径，比全盘扫描可靠得多。
    from_log = game_dir_from_xxmi_log(ports, launcher, config_path)
    if from_log is not None:
        return from_log
    # ④ 兜底：自动搜索游戏本体（不硬编码任何盘符/目录）
    #
    # `allow_scan=False` 时**绝不扫盘** —— 界面刷新（get_state）走的就是这条路。
    # pywebview 的 js_api 调用是在 GUI 线程上执行的，这里一旦扫遍所有盘符，窗口渲染
    # 会被一起冻住：2026-10-01 实测从零启动时窗口出现后一直白屏，日志里
    # `get_state()` → `scan()` 之间隔了 18 秒，用户看到的就是"窗口亮得慢、没有加载页"。
    if not allow_scan:
        return None
    guess = ports.environment.auto_detect_game_dir()
    return Path(guess) if guess else None


def detect_render_api(ports, game_dir: Path) -> str:
    """Heuristically detect the main graphics API from the latest ReShade.log entries."""
    # ⚠️ 厂商段**不能写死**（2026-10-07 修）：国服 `Hypergryph`、国际服与其它渠道
    #    `Gryphline`；写死一家会让国际服用户这边**永远读不到 Player.log** ⇒ 检测不出渲染 API。
    player_log: Path | None = None
    for folder in ports.environment.local_low_dirs():
        candidate = folder / "Player.log"
        if ports.files.is_file(candidate):
            player_log = candidate
            break
    if player_log is not None:
        try:
            player_text = ports.files.read_text(player_log, encoding="utf-8", errors="replace")
        except OSError:
            player_text = ""
        # Endfield may initialize auxiliary Vulkan/DLSS subsystems even when the
        # launcher is told to use DX11.  The explicit "Forcing GfxDevice" line is
        # the API actually selected for the render device, so it must win over the
        # later auxiliary Vulkan lines.
        if "Forcing GfxDevice: Direct3D 11" in player_text or "Forcing GfxDevice: Direct3D11" in player_text:
            return "d3d11"
        if "Forcing GfxDevice: Direct3D 12" in player_text or "Forcing GfxDevice: Direct3D12" in player_text:
            return "d3d12"
        if "Forcing GfxDevice: Vulkan" in player_text:
            return "vulkan"
        if "Vulkan init" in player_text or "VK_LAYER" in player_text:
            return "vulkan"
        if "DirectX 11" in player_text or "D3D11" in player_text:
            return "d3d11"
        if "D3D12" in player_text or "DirectX 12" in player_text:
            return "d3d12"
    log_path = Path(game_dir) / "ReShade.log"
    try:
        text = ports.files.read_text(log_path, encoding="utf-8", errors="replace")
    except OSError:
        return "unknown"
    if not text:
        return "unknown"
    swap = max(text.rfind("CreateSwapChainForHwnd"), text.rfind("CreateSwapChain"))
    if swap < 0:
        swap = len(text)
    pos11 = text.rfind("D3D11CreateDeviceAndSwapChain", 0, swap + 1)
    pos12 = text.rfind("D3D12CreateDevice", 0, swap + 1)
    if pos12 > pos11:
        return "d3d12"
    if pos11 > pos12:
        return "d3d11"
    overall12 = text.rfind("D3D12CreateDevice")
    overall11 = text.rfind("D3D11CreateDeviceAndSwapChain")
    if overall12 > overall11:
        return "d3d12"
    if overall11 >= 0:
        return "d3d11"
    return "unknown"


def detect_existing_reshade(ports, config: Any) -> dict[str, Any] | None:
    """游戏目录里已经有一份能用的 ReShade 吗（`ReShade.ini` + 至少一个 proxy）。"""
    game_dir = detect_game_dir(ports, config)
    if game_dir is None:
        return None
    ini = game_dir / "ReShade.ini"
    proxies = [game_dir / name for name in ("dxgi.dll", "d3d12.dll")
               if ports.files.is_file(game_dir / name)]
    if ports.files.is_file(ini) and proxies:
        return {
            "game_dir": str(game_dir),
            "ini": str(ini),
            "proxies": [str(path) for path in proxies],
        }
    return None
