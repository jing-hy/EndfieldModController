# SPDX-License-Identifier: AGPL-3.0-only
"""构造、配置热重载、窗口与通用工具；其它 mixin 的共享底座。"""
from __future__ import annotations


import base64
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from ... import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ...messages import msg
from ...usecases.session import state as uc_state
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect



def _is_admin() -> bool:
    """当前进程是不是管理员（**判不出来就当作是** —— 别拿它挡正常流程）。"""
    if os.name != "nt":
        return True
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return True

# 拖进 Mod 库页面的压缩包格式（用户 2026-10-01：「需要增加支持拖入 7z」「rar 也要」）。
# zip 走标准库（自带 zip-slip 防护），7z/rar 走外部解压器（见 dependencies.find_archive_tool）。
IMPORT_SUFFIXES = (".zip", ".7z", ".rar")

# ── 导入压缩包的大小上限（2026-10-03 用户选 A：**直接去掉原来那个 600 MB**）──────
# 用户报：「**mod 超过 600mb 就显示请手动解压放入，但是动态还一直卡在那里，
# 为什么定额这么低**」。两件事分别处理：
#   ① **600 MB 本身过时**：它来自更早"一次性 base64 传整包"的时代（那条路在
#      `import_mod_archive`，限额 300 MB，注释写着"避免超大包把内存和调用参数撑爆"）。
#      而**分块上传是流式 `open(..., "ab")` 直接写磁盘的**、全程不把整包读进内存
#      ⇒ 没有技术上必须卡在 600 MB 的理由。**用户明确选了 A（直接去掉限额）**。
#   ② **"卡住"的根因是超限时的写法**：原实现只 `return {"ok": False}`，**不删**已写进
#      磁盘的 `.part`、**不清理** `_import_sessions` 会话、**不更新**任务状态 ⇒
#      进度停在超限那一刻、临时文件留在 `runtime\_incoming\`。
#
# 现在：**不再按大小拒绝**（交给磁盘空间），只留一个**防呆**上限 ——
# 挡住"误拖一个几十 GB 的包把磁盘塞满"这种自伤；一旦触发就彻底清理并如实说明。
# 8 GB：正常 Mod（含那个 912 MB 的）都在它之下，而它又远小于"误拖整个盘"的量级。
IMPORT_HARD_CAP_BYTES = 8 * 1024 ** 3


def _keep_failed_import(config: Any, archive: Path, name: str = "") -> Path:
    r"""把导入失败的包**搬到用户能找到的地方**并返回它的新路径。

    ⚠️ **为什么必须搬**（2026-10-03 用户：「**而且它显示的文件地址也显示找不到**」）：
    拖入时包先落在 `runtime\\_incoming\\<token>.zip`，而 `import_mod_finish()` 与
    `import_mod_archive()` 的 `finally` **不管成功失败都会删掉它** ⇒ 我在弹窗里给出的
    `source_path` **在显示出来的时候就已经不存在了**，用户点"打开文件夹"只会看到"找不到"。

    现在失败时**不删**，搬进 `<数据根>\runtime\需手动解压\`（固定、可见、不会被自动清理），
    返回搬过去之后的路径 —— 那个路径**真的存在**，用户可以自己去解压。
    搬不动（磁盘满 / 权限）就退回原路径并保持文件不动，**绝不因为搬不动就把包弄丢**。
    """
    archive = Path(archive)
    try:
        dest_dir = Path(config.runtime_path) / "需手动解压"
        dest_dir.mkdir(parents=True, exist_ok=True)
        # ⚠️ **用用户认识的原始文件名**（`name`），而不是内部的 `<token>.zip`。
        # 拖入时落盘名是 `<时间戳>-<pid>-<hash>.zip`，直接搬过去用户根本不知道那是啥
        #（实测：提示里出现 `1791028589-39772-59503.zip`，毫无意义）。
        wanted = Path(str(name or "")).name or archive.name
        target = dest_dir / wanted
        counter = 1
        while target.exists():
            counter += 1
            target = dest_dir / f"{Path(wanted).stem}_{counter}{Path(wanted).suffix}"
        archive.replace(target)          # 同盘 move；跨盘会退化成 copy+unlink
        return target
    except OSError:
        return archive


def _manual_extract_hint(reason: str, archive: Path, library: Path) -> str:
    """把一条解压错误变成**用户可以照做的指引**（含文件地址与目标地址）。

    用户 2026-10-03 原话：「**解压失败弹窗应该给出文件地址和目标地址，让用户自行解压
    放进去，下载的解压也是**」。所以这里统一产出：原因 + 压缩包在哪 + 应该解压到哪 +
    一条可以直接复制的命令（用 Windows 自带 tar，不必先装 7-Zip）。
    """
    archive = Path(archive)
    library = Path(library)
    stem = archive.stem
    lines = [
        str(reason or "解压失败").strip(),
        "",
        "**压缩包**（已帮你留好，没有删除）：",
        f"  {archive}",
        "",
        "**它应该解压到**（把解压出来的 Mod 文件夹放进这里）：",
        f"  {library}",
        "",
        f"手动做法：把上面那个包解压，得到 `{stem}` 文件夹（如果解压出来是好几层，"
        f"只保留最外层那一层就行），整个文件夹放进 Mod 库，再回界面点「重新扫描」。",
        "",
        "如果手边没有解压软件，Windows 自带的 tar 就能解（在 PowerShell 里跑）：",
        f'  tar -xf "{archive}" -C "{library}"',
    ]
    return "\n".join(lines)
IMPORT_SUFFIX_HINT = " / ".join(IMPORT_SUFFIXES)


def _tree_digest(root: Path) -> str:
    """算一个目录的内容指纹（相对路径 + 每个文件内容的 sha256），用于**判重复**。

    只比"文件名 + 内容"，与大小写/时间戳无关。用户 2026-10-03 反馈「去重没做好，
    现在莱万汀那里有两个一样的」——那两份 82 个文件的指纹逐一相同。
    """
    import hashlib

    digest = hashlib.sha256()
    files = sorted(p for p in root.rglob("*") if p.is_file())
    for path in files:
        digest.update(str(path.relative_to(root)).encode("utf-8", "surrogateescape"))
        digest.update(b"\0")
        try:
            with open(path, "rb") as handle:
                while True:
                    block = handle.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(hashlib.sha256(block).digest())
        except OSError:
            # 读不到的文件（被占用/权限）不该让判重崩掉，用路径占位并继续
            digest.update(b"<unreadable>")
        digest.update(b"\0")
    return digest.hexdigest()


class CoreMixin:
    """构造、配置热重载、窗口与通用工具；其它 mixin 的共享底座。"""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config = AppConfig.load(config_path)
        # ⚠️ **配置热重载**（2026-10-03 用户要求：「我没在运行管理器，实例读的不是应该随着修改
        # 实时更新吗，**改一下就读一次**」）。
        # 原来 `self.config` 是启动时 load 一次、之后一直用内存那份 —— 于是"改了设置不重启
        # 就不生效"（实测：他把 `mod_backup_dir` 改成 `D:\zmdmod\mod集合` 并写进了 config.json，
        # 但跑着的进程仍然往旧的 `mod-test\mod-backup` 备份）。
        # 这里记下文件路径与 mtime；`config` 通过下面的 property 每次访问时比对，
        # 磁盘上变了就**重新读一遍**（并保留进程内动态改过的那些字段的语义：读进来就是最新的）。
        self._config_path = Path(self.config._config_path) if getattr(self.config, "_config_path", None) else None
        self._config_mtime = self._config_file_mtime()
        # 数据根（程序目录）被改名/搬走时，`AppConfig.load` 会把配置里残留的旧绝对路径
        # 自动改回相对路径 —— 这里留痕，排查"路径怎么变了"时有据可查
        # （用户 2026-10-02 群反馈：「我把主路径改了文件名，然后他没识别出来」）。
        for note in list(getattr(self.config, "_relocated", []) or []):
            launcher._append_log(self.config, f"数据根与配置里记录的不同，已自动纠正路径 {note}")
        self.config.ensure_dirs()
        # ⚠️⚠️ **下面这段原先缩进在 `config` 的 setter 里**（2026-10-04 修正）。
        #
        # 症状：它看起来是 `__init__` 的尾巴，其实整个函数体都属于
        # `@config.setter def config(...)` —— 因为 `__init__` 在 `self.config = load(...)`
        # 之后就没有语句了，后面那段 8 空格缩进的代码紧跟在 setter 的 `self._config = value`
        # 后面。为什么一直没炸：`__init__` 第 129 行那句赋值**本身就会触发 setter**，
        # 于是这些初始化"顺带"跑了一次 —— 靠巧合工作。
        #
        # 代价（真实后果）：任何 `api.config = xxx` 赋值（测试里就有、将来热重载也可能走）
        # 都会**重置正在进行的下载任务状态**（`_mod_dl` 变回空表）、清掉 Mod 列表缓存、
        # 换掉 `_ui_ready` 事件（正在等的预热线程永远等不到），并**再起一个预热线程**
        # （重复全盘扫描、重复拉公告/角色表）。现在归位：setter 只赋值。
        # 会话态**一次装配**：键与清单只在用例层 initial_session_state（别再零散赋值，
        # 否则"某个字段没重置"这种 bug 会散在 113 行里）。
        for key, value in uc_state.initial_session_state().items():
            self.session_ports.state.set(key, value)
        # 并发原语（锁 / Event / 线程）由接口层自己造 —— 端口只管状态存取。
        # ★ 预热线程与首屏 get_state() 会**同时**想要这份扫描结果（2026-10-07）⇒ 用 RLock：
        #   没有它两边各扫一遍（首屏那遍等于白等），有它则后来者等先来的那次结果。
        self._mods_lock = threading.RLock()
        # 「下载中关窗口要弹窗提示」用（用户 2026-10-02）：用户在确认框里点了「仍然退出」
        # 后置 True，closing 事件就放行。**不是 `_<key>` 形式的会话态**，所以不进用例层清单。
        self.exit_confirmed = False
        self._avatar_lock = threading.Lock()
        self._official_lock = threading.Lock()
        self._official_cancel = threading.Event()
        self._store_lock = threading.Lock()
        self._mod_dl_lock = threading.Lock()
        self._modbackup_lock = threading.Lock()
        self._apply_lock = threading.Lock()
        self._ui_ready = threading.Event()
        # 界面最后一次发请求的时刻（`monotonic`）；导出诊断包用它判「界面是不是还活着」。
        self._ui_seen_at: float | None = None
        self._update_check_lock = threading.Lock()
        self._start_warm_up()

    def _start_warm_up(self) -> None:
        """起（或复用）那个唯一的后台预热线程。

        抽出来是为了**不会再起第二个**：原来它写在 config setter 里，每次赋值都会多一个。
        已经有活着的预热线程时直接返回。
        """
        current = getattr(self, "_warm_up_thread", None)
        if current is not None and current.is_alive():
            return
        self._warm_up_thread = threading.Thread(target=self._warm_up, name="mc-warm-up", daemon=True)
        self._warm_up_thread.start()

    def ui_ready(self) -> dict[str, Any]:
        """前端首屏渲染完成后调用：这时才允许后台开始全盘探测。"""
        self._ui_ready.set()
        self._note_ui_alive()
        try:
            from ... import startup_trace

            startup_trace.mark_once("frontend_ready")
        except Exception:  # noqa: BLE001 —— 打点失败绝不能影响启动
            pass
        return {"ok": True}

    # ── 配置热重载（用户 2026-10-03：「改一下就读一次」）──────────────────────

    def _config_file_mtime(self) -> float:
        try:
            path = getattr(self, "_config_path", None)
            return path.stat().st_mtime if path else 0.0
        except OSError:
            return 0.0

    @property
    def config(self):
        """读取配置 —— **磁盘上变了就重新读一遍**。

        为什么这么做：`self.config` 原先只是启动时 load 的一份内存副本，用户改了设置
        （例如「Mod 备份目录」）之后，跑着的进程仍然按旧值干活，必须重启才生效 ——
        他实测遇到的就是这个（改成了 mod集合，却还往 mod-backup 备份）。
        判据用 **mtime**（比每次都读文件便宜），只有真的变了才重新 load；
        load 会顺带做路径自愈与默认值迁移，与启动时走的是同一条路。
        """
        # ★★ 判据（要不要重载 / 内存里有未落盘改动就绝不重载）在用例层 config_reload_needed：
        #    磁盘上那份**必然比内存旧**，reload 会把刚改的值整份丢掉，紧接着 save() 再把旧值
        #    写回去 —— 用户看到的就是"关掉之后过一会又自己打开"（2026-10-06）。
        unsaved = bool(getattr(self._config, "has_unsaved_changes", None)
                       and self._config.has_unsaved_changes())
        mtime = self._config_file_mtime()
        path = getattr(self, "_config_path", None)
        if not uc_state.config_reload_needed(
                unsaved, path, mtime, getattr(self, "_config_mtime", None)):
            return self._config
        try:
            reloaded = AppConfig.load(path)
        except Exception:  # noqa: BLE001 —— 读坏了就继续用内存里这份，绝不因此崩
            return self._config
        self._config = reloaded
        self._config_mtime = mtime
        try:
            from ... import fastnet

            for setter, value in uc_state.fastnet_settings(reloaded).items():
                getattr(fastnet, setter)(value)
        except Exception:  # noqa: BLE001
            pass
        mtime = self._config_file_mtime()
        path = getattr(self, "_config_path", None)
        if path and mtime and mtime != getattr(self, "_config_mtime", None):
            try:
                reloaded = AppConfig.load(path)
            except Exception:  # noqa: BLE001 —— 读坏了就继续用内存里这份，绝不因此崩
                return self._config
            self._config = reloaded
            self._config_mtime = mtime
            try:
                from ... import fastnet

                fastnet.set_policy(getattr(reloaded, "download_boost", "auto"))
                fastnet.set_line_mode(getattr(reloaded, "download_line", "auto"))
                fastnet.set_proxy(getattr(reloaded, "download_proxy", ""))
            except Exception:  # noqa: BLE001
                pass
        return self._config

    @config.setter
    def config(self, value) -> None:
        """只赋值 —— 初始化逻辑一律在 `__init__` 里（见那边的说明）。"""
        self._config = value

    # ------------------------------------------------------------------
    # Mod 备份仓（用户 2026-10-01 要求）
    # ------------------------------------------------------------------

    def _panel_status_for_ui(self) -> dict[str, Any]:
        """统一面板状态（设置页滑块 / 首屏提示共用**同一套判据**，在用例层 panel_status_view）。

        2026-11-29 起面板默认由**外部覆盖层**承载，旧 addon 判据只在回退成
        panel_backend="reshade" 时用。前端只看 ready 与 message 两个字段，
        两种载体都在用例层补齐，避免前端改三处。
        """
        from ... import overlay_host

        html = overlay_host.overlay_html_path()
        return uc_state.panel_status_view(
            backend=uc_state.panel_backend(self.config),
            enabled=bool(getattr(self.config, "panel_enabled", True)),
            ready=html.is_file(),
            path=str(html),
            hotkey=uc_state.panel_hotkey(self.config, overlay_host.DEFAULT_HOTKEY),
            actions_present=(self.config.controller_dir / "actions.tsv").is_file(),
            reshade_status=lambda: reshade_integration.panel_status(self.config),
        )

    def __getattribute__(self, name: str):
        """给**前端能调到的每个公开方法**包一层：抛异常时把 traceback 记进日志。

        为什么需要（2026-10-03，来自一份外部诊断包）：日志里只有
        `[ui] 前端错误: rejection: 'NoneType' object has no attribute 'lstrip'`
        —— Python 侧的堆栈在 pywebview 边界就丢了，**定位不到是哪一行**，
        只能靠人肉去扫全文找可疑调用点。包一层之后，崩在哪一行直接写进日志。
        只对公开（不以 `_` 开头）的可调用属性生效，属性访问/内部方法不受影响。
        """
        attr = object.__getattribute__(self, name)
        if name.startswith("_") or not callable(attr):
            return attr

        def wrapper(*args, **kwargs):
            recent = object.__getattribute__(self, "_recent_calls")
            recent.append(name)
            del recent[:-8]
            try:
                return attr(*args, **kwargs)
            except Exception:  # noqa: BLE001 - 记完照旧抛出，行为不变
                import traceback

                try:
                    from ... import diagnostics

                    diagnostics.log_event(
                        self.config,
                        f"后端异常 @ {name}(): {traceback.format_exc()}"[:4000],
                        category="ui",
                    )
                except Exception:  # noqa: BLE001 - 记录失败不能掩盖原异常
                    pass
                raise

        return wrapper

    def mark_strong_repair_prompted(self) -> dict[str, Any]:
        """前端弹过「强力修复」窗之后**立刻**调 —— 同一档不再重复弹。"""
        from ... import crashwatch

        return crashwatch.mark_strong_repair_prompted(self.config)

    def open_path_in_explorer(self, target: str, fallback_parent: bool = False) -> dict[str, Any]:
        """打开文件/文件夹（崩溃包、设置页「运行目录」都用它）。

        `fallback_parent=True`：目标**还没生成**时（例如控制器产物目录 MC_Controller，
        要跑过一次「一键启动」/「热重载」才会出现）退到最近的已存在上级目录再打开，并回一句说明 ——
        设置页「运行目录」点「打开」不该只丢一句「路径不存在」。
        """
        from ... import diagnostics

        # 老前端会把弹窗里的一整行当路径传进来（`…launch.log info=… sha256=…`），先截成纯路径。
        target = diagnostics._normalize_open_target(target)
        result = diagnostics.open_path(self.config, Path(target))
        if result.get("ok") or not fallback_parent:
            return result
        candidate = Path(target)
        for _ in range(4):
            parent = candidate.parent
            if parent == candidate:
                break
            candidate = parent
            if not parent.is_dir():
                continue
            opened = diagnostics.open_path(self.config, parent)
            if opened.get("ok"):
                opened["message"] = (f"「{Path(target).name}」还没生成，已打开它的上级目录：{parent}")
                opened["fallback"] = str(parent)
            return opened
        return result

    def _prune_missing_selection(self) -> list[str]:
        """把"库里已经没有了、但还留在勾选里"的 Mod 清出去，返回被清掉的 id。

        为什么必须有（用户 2026-10-01 原话：「如果手动删 mod 库中文件，会导致 mod 库
        选中 0 个，但是启动提示崩溃风险」）：selected_mods 是**上次**的勾选快照，库里
        的文件被人手动删了就再也对不上；界面按扫描结果渲染 → 显示"选中 0 个"，可
        runtime/_state/mod_conflicts.json 里还躺着上一次算的冲突 → 启动前照样弹窗。

        代价说明：只改**勾选**与控制器自己的 staging 产物，**绝不碰 Mod 库**（数据安全红线）。
        判据（拆哪几个、留哪几个、要不要重铺）在用例层 split_selection / stale_staging_names。
        """
        # ⚠ 必须先丢掉 Mod 列表缓存：self._mods() 是按扫描结果缓存的，用户手动删库文件
        #   不会让它失效 —— 拿旧缓存比对等于什么都没清（这正是这个 bug 隐蔽的地方）。
        self._invalidate_mods()
        try:
            existing = {mod.id for mod in self._mods()}
        except Exception:  # noqa: BLE001 - 扫描失败就当没有可清理的
            return []
        kept, dropped = uc_state.split_selection(self.config.selected_mods or [], existing)
        # 第二种现场（2026-10-01 一份真实反馈的诊断包）：**Mod 库里一个都没有**，可
        # EFMI/Mods 里还躺着一堆上次生成的 MC_* —— 自检拿它们互相一比就报"Mod 资源冲突"，
        # 启动前弹窗，用户看到的是"我库里没有皮肤也报错"。所以还要看 staging 对不对得上。
        stale = self._stale_staging(set(kept))
        if not dropped and not stale:
            return []
        if dropped:
            self.config.selected_mods = kept
            try:
                self.config.save()
            except (OSError, ValueError):
                pass
            self.session_ports.observe.log(
                uc_state.selection_prune_message(dropped, len(kept)))
        if stale:
            self.session_ports.observe.log(
                uc_state.stale_staging_message(stale, self.config.staging_mods_path))
        # 旧的冲突结论不再对应当前这套 Mod → 作废，否则会被当成"仍然有风险"
        try:
            diagnostics.mod_conflict_state_path(self.config).unlink()
        except OSError:
            pass
        # staging 必须跟选择对齐：库里的文件被删了，可 MC_<它> 还在 Mods 里 —— 那份产物
        # 照样会被 EFMI 加载，于是"界面上没这个 Mod、游戏里却还在"。
        try:
            from ... import eff

            active_ids = kept if getattr(self.config, "efmi_injection", True) else []
            result = activation.stage_and_prepare(
                self.config.library_path,
                self.config.staging_mods_path,
                self.config.runtime_path,
                selected_ids=active_ids,
                hotkey_takeover=bool(getattr(self.config, "hotkey_takeover", False)),
                allow_same_character=bool(getattr(self.config, "allow_same_character_mods", False)),
                prefer_internal_dependencies=self.config.prefer_internal_dependencies,
                eff_mods_dir=eff.mods_dir(self.config),
                eff_enabled=bool(getattr(self.config, "eff_injection", True)),
            )
            self.session_ports.observe.log(
                "已按剩下的勾选重建 staging（未勾选时清空；Mod 库未动）")
            self._note_if(uc_state.restage_kept_manual_message(result.get("kept_manual") or []))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(uc_state.restage_failed_message(exc))
        self._invalidate_mods()
        return dropped

    def _stale_staging(self, kept_ids: set[str]) -> list[str]:
        """staging 里那些**与当前勾选对不上**的 MC_* 目录名（空勾选时 = 全部）。

        期望的名字由接口层用 core.safe_name 算好传进去（用例层不认识那个门面）；
        "哪些算过期、反查失败时要不要动"在用例层 stale_staging_names。
        """
        root = self.config.staging_mods_path
        if not root.is_dir():
            return []
        try:
            current = [
                item.name for item in root.iterdir()
                if item.is_dir() and item.name.startswith("MC_") and item.name != "MC_Controller"
            ]
        except OSError:
            return []
        resolved = True
        expected: set[str] = set()
        try:
            expected = {
                f"MC_{core.safe_name(mod.group)}_{core.safe_name(mod.name)}"
                for mod in self._mods()
                if str(mod.id) in kept_ids
            }
        except Exception:  # noqa: BLE001 - 反查失败就不动 staging（宁可留着）
            resolved = False
        return uc_state.stale_staging_names(
            current, kept_ids, expected, mods_resolved=resolved)

    def shutdown(self) -> dict[str, Any]:
        """窗口关闭时收尾：停掉后台任务并释放引用，确保进程能干净退出。"""
        try:
            if self._dep_task:
                self._dep_task["running"] = False
        except Exception:  # noqa: BLE001
            pass
        try:
            from ... import diagnostics

            stop = getattr(diagnostics, "stop_process_monitor", None)
            if callable(stop):
                stop(self.config)
        except Exception:  # noqa: BLE001
            pass
        return {"ok": True}

    def _report_startup_timeline_once(self, payload: dict[str, Any]) -> None:
        """首屏那次 get_state 收尾时，把启动时间线写进日志（**只写一次**）。

        为什么在这里：加载页等的就是这次 get_state 的返回，把这一刻记下来，"窗口出现但
        加载页不动"的耗时才有据可查（用户 2026-11-05 报「出加载页面和在加载页面都很久」）。
        写日志失败一律吞掉 —— 打点绝不能影响启动本身。
        """
        if getattr(self, "_startup_timeline_logged", False):
            return
        self._startup_timeline_logged = True
        try:
            from ... import startup_trace

            startup_trace.mark("first_state")
            launcher._append_log(self.config, startup_trace.report_line())
        except Exception:  # noqa: BLE001
            pass

    def _run_background(self, func, *args, **kwargs) -> None:
        """把重活丢到后台线程执行（**刻意抽成方法，测试里可替换成同步调用**）。

        为什么需要：2026-10-06 反馈「这个按钮反应也太慢了吧，过了好几秒才会同步统一管理器
        和 mod 锁定快捷键」—— `prepare()` 这类重活同步跑会把接口堵住。但它又必须在
        `set_hotkey_takeover` 的语义里"确实发生"（既有回归测试
        `test_switch_deploys_panel_and_locks_mod_keys` 就要求锁键后 staging 的 key
        被改写），所以做成可注入：生产走线程，测试里换成同步，两边都成立。
        另：**不要在测试之外直接起裸线程** —— 游离线程会跨用例污染共享目录。
        """
        import threading

        threading.Thread(target=lambda: func(*args, **kwargs), daemon=True).start()

    def _resolve_dialog_dir(self, raw: str, *, is_dir: bool) -> str:
        text = str(raw or "").strip()
        if not text:
            return ""
        try:
            target = self.config.resolve_path(text)
        except Exception:  # noqa: BLE001
            target = Path(text)
        if not is_dir and target.suffix and not target.is_dir():
            target = target.parent
        for candidate in (target, *target.parents):
            try:
                if candidate.is_dir():
                    return str(candidate)
            except OSError:
                continue
        return ""

    def _native_file_dialog(self, directory: bool, title: str = "",
                            file_types: tuple[str, ...] = (),
                            initial_dir: str = "") -> dict[str, Any]:
        """用 pywebview 系统原生对话框选路径（tkinter 在打包版里被排除，统一走这里）。"""
        try:
            import webview  # type: ignore
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("dialog.pywebview_missing", error=exc)}
        window = getattr(self, "_window", None)
        if window is None:
            try:
                windows = list(getattr(webview, "windows", []) or [])
                window = windows[0] if windows else None
            except Exception:  # noqa: BLE001
                window = None
        if window is None:
            return {"ok": False, "message": msg("dialog.window_not_ready")}
        dialog_type = webview.FOLDER_DIALOG if directory else webview.OPEN_DIALOG
        # `file_types`（2026-10-05 加）：换预览图时**只列图片**，别让用户在一堆 dll 里翻。
        # pywebview 对空元组不保证兼容 ⇒ 只在真的有过滤条件时才带这个关键字。
        kwargs: dict[str, Any] = {"allow_multiple": False}
        resolved_dir = self._resolve_dialog_dir(initial_dir, is_dir=directory)
        if resolved_dir:
            kwargs["directory"] = resolved_dir
        if file_types:
            kwargs["file_types"] = file_types
        try:
            try:
                picked = window.create_file_dialog(dialog_type, **kwargs)
            except TypeError:      # 老版本 pywebview 不接受这些关键字
                try:
                    picked = window.create_file_dialog(dialog_type, allow_multiple=False)
                except TypeError:
                    picked = window.create_file_dialog(dialog_type)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("dialog.open_failed", error=exc)}
        if not picked:
            return {"ok": False, "cancelled": True, "message": "cancelled"}
        path = picked[0] if isinstance(picked, (list, tuple)) else picked
        if not path:
            return {"ok": False, "cancelled": True, "message": "cancelled"}
        return {"ok": True, "path": str(path)}

    def confirm_exit(self) -> dict[str, Any]:
        """用户在"正在下载，仍要退出吗"的框里点了"仍然退出"。

        ⚠️⚠️ **必须保证"一定退得掉"**（2026-10-03 用户：「**还有退出弹窗也卡死**」）。
        原先这里是「`self.shutdown()` → `os._exit(0)`」串行执行：
        `shutdown()` 要停下载线程、收尾文件，**它一旦卡住（等锁 / 等线程 / 等网络），
        后面的 `os._exit` 就永远执行不到**，而前端还在 `await` 这个调用的返回 ——
        表现就是"点了仍然退出，然后整个程序卡死"。
        现在：**标记 + 日志立刻做，收尾丢到后台线程且硬限时，主线程直接退出**。
        """
        self.exit_confirmed = True
        try:
            launcher._append_log(self.config, "用户确认在下载中退出程序")
        except Exception:  # noqa: BLE001
            pass

        def _cleanup() -> None:
            try:
                self.shutdown()
            except Exception:  # noqa: BLE001
                pass
            os._exit(0)

        threading.Thread(target=_cleanup, daemon=True).start()
        # 给收尾最多 2 秒；到点无论如何都退（daemon 线程会随进程一起结束）
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            time.sleep(0.05)
        os._exit(0)

    def open_external(self, url: str) -> dict[str, Any]:
        """用系统默认浏览器打开链接（只允许 http/https，避免被塞本地路径）。"""
        import webbrowser

        if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
            return {"ok": False, "message": msg("link.http_only")}
        try:
            webbrowser.open(url)
            launcher._append_log(self.config, f"打开链接: {url}")
            return {"ok": True, "url": url}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": str(exc)}

    def _dep_busy_result(self, wanted: str) -> dict[str, Any] | None:
        """有别的下载任务在跑时，给"想开始新任务"的入口一个**明确的拒绝**（没有就返回 None）。

        ⚠️ 2026-10-16 修（反馈者报「更新不了」，诊断包 20261015-233155）：这些入口原来
        一律"有任务在跑就返回它的进度"—— 静默返回**另一个任务**的进度。对用户等于"点了
        没反应"，更坏的是点「程序更新」时会把组件任务的进度当自更新进度、结束后又按
        「已下载」收尾（前端判据是消息里含"完成"），于是"提示已下载、其实什么都没下"，
        而日志里一个字都没有。现在改成如实拒绝 + 落日志（判据与文案在用例层 dep_busy）。
        """
        message_or_none = uc_state.dep_busy(self.session_ports.state.get("dep_task") or {}, wanted)
        if message_or_none is None:
            return None
        self.session_ports.observe.log(
            uc_state.dep_busy_log(wanted, message_or_none["message"]))
        return message_or_none

    def open_path(self, path: str) -> dict[str, Any]:
        target = Path(path).expanduser().resolve()
        if not target.exists():
            return {"ok": False, "message": f"path does not exist: {target}"}
        # 2026-10-01 修（⑪）：前端传什么就打开什么，而 Windows 上 `os.startfile`
        # 对 exe/bat/lnk 是**执行** —— 一旦页面里被注入脚本，就是"任意代码执行"。
        # 现在只允许打开本程序自己的目录（runtime / 配置目录 / Mod 库）与游戏目录，
        # 并且**不直接运行**可执行文件（要跑什么请用对应功能按钮）。
        exec_suffixes = (".exe", ".bat", ".cmd", ".com", ".ps1", ".vbs", ".msi", ".lnk", ".scr")

        allowed = [self.config.runtime_path, self.config.base_dir, self.config.library_path]
        game_dir = reshade_integration.detect_game_dir(self.config)
        if game_dir is not None:
            allowed.append(game_dir)
        # 白名单与"不直接运行可执行文件"两条判据在用例层 open_path_rejection。
        rejection = uc_state.open_path_rejection(
            exists=target.exists(), target=str(target), name=target.name,
            allowed=any(fsutil.is_within(root, target) for root in allowed),
            executable=bool(target.is_file() and target.suffix.lower() in exec_suffixes))
        if rejection is not None:
            return rejection
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if sys.platform.startswith("win"):
            # ⚠️ 与 `diagnostics.open_path` 用**同一套**定位逻辑（2026-11-16）：
            #    目录 = 直接进入它（旧写法对目录用 `/select,` 只会打开父目录并高亮，
            #    用户看到的是"没跳过去"）；文件 = `explorer "/select,<路径>"`；
            #    路径里含逗号时 `/select,` 会被切断，只能退回打开父目录并说明。
            #    命令行里**不许**出现 cmd 黑窗 ⇒ Popen 一律带 CREATE_NO_WINDOW。
            ok, note = diagnostics._reveal_target(target, creationflags)
            if not ok:
                return {"ok": False, "message": note}
            result: dict[str, Any] = {"ok": True, "path": str(target)}
            if note:
                result["message"] = note
            return result
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)], creationflags=creationflags)  # noqa: S603,S607
        else:
            subprocess.Popen(["xdg-open", str(target)], creationflags=creationflags)  # noqa: S603,S607
        return {"ok": True, "path": str(target)}

    def log(self) -> dict[str, Any]:
        return {
            "library": str(self.config.library_path),
            # ★ 2026-12-13：读的是**派生值**（生效 EFMI 的 Mods），不是配置里那个可能过期的
            #   字段 —— 界面与"打开目录"要和游戏实际读取的位置一致（判据见
            #   usecases/config/staging.py）。派生不出来时才退回字段值。
            "staging": str(self.config.staging_auto_value),
            "runtime": str(self.config.runtime_path),
            "controller": str(self.config.controller_dir),
            "reshade": str(self.config.reshade_runtime_path),
        }
