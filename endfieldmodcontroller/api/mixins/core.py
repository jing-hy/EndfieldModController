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
        self._mods_cache = None
        # ★ 统一面板的门禁（2026-12-04 用户要求「不管有没有注入、是不是 emc 启动的，就直接开」）:
        #   这里记「最后一次从管理器下发启动」的 monotonic 时刻；面板监督线程用它判
        #   「这次游戏是不是我们拉起来的」。0 = 本次会话还没启动过。
        self._launch_intent_at: float = 0.0
        # 这一趟启动**真的拉起过 XXMI** 的时刻（2026-12-06 用户指出：「xxmi 会在启动后关掉」，
        # 所以统一面板不能用"当前 XXMI 进程还在不在"判断 —— 那是启动完成后必然为假的判据）。
        self._xxmi_launched_at: float = 0.0
        # ★ 预热线程与首屏 `get_state()` 会**同时**想要这份扫描结果（2026-10-07）⇒ 加一把锁：
        #   没有它，两边各扫一遍（首屏那遍等于白等），有它则后来者等先来的那次结果。
        self._mods_lock = threading.RLock()
        # 缓存代次：`_invalidate_mods()` 一加，正在进行的扫描结果就作废（见 `_mods`）
        self._mods_gen = 0
        self._dep_task: dict[str, Any] | None = None
        # Mod 下载（粘贴网址 → 并行下载 → 自动解压入库）：任务表 + 一把入库锁
        # （下载并行、解压入库串行 —— 用户 2026-10-02 要求"并行多线程下载"）
        self._mod_dl: dict[str, Any] = {"done": True, "items": [], "cancel": False, "pause": False}
        # 角色立绘下载任务（2026-11-28）：单例、由角色墙那个按钮显式触发，
        # **不再随进角色墙自动联网**（用户：「不应该每次启动都连接」）。
        self._avatar_task: dict[str, Any] | None = None
        self._avatar_lock = threading.Lock()
        # 官方文件修复任务（2026-12-04）：与依赖/立绘任务同一形状，供下载页显示；
        # 每个 item 是「一个与官方大小不符、需要从官方 CDN 补回的文件」。
        self._official_task: dict[str, Any] | None = None
        self._official_lock = threading.Lock()
        # **待办队列 + "worker 在不在跑"标记**（2026-10-07 加）。
        # 用户原话：「把下载从依赖里面抽出来……**下载可以后台进行，可以追加任务**，
        # 看商城不用下一个就跳转一次，但是要有动态」。
        # 以前 `start_mod_download` 一见 `done=False` 就拒绝（"上一批还在下载中"）——
        # 逛商城那种"看到一个加一个"的用法会被反复挡住。现在改成：新项塞进这里，
        # 由**同一个** worker 循环取件。**任何时刻只有一个 worker**，`_mod_dl` 不会被
        # 两方并发改写（那条是 2026-10-04 的教训，见 `resume_mod_downloads` 的注释）。
        self._mod_dl_pending: list[dict[str, Any]] = []
        self._mod_dl_running = False
        # Mod 商城的后台任务（补全索引 / 批量扫描更新）。**GUI 线程上不发这些请求** ——
        # 一次索引是 15 个请求，挂在界面上就是"点一下卡住"。统一放这里，前端轮询进度。
        self._store_task: dict[str, Any] | None = None
        self._store_lock = threading.Lock()
        # 「下载中关窗口要弹窗提示」用（用户 2026-10-02）：用户在确认框里点了
        # 「仍然退出」后置 True，closing 事件就放行。
        self.exit_confirmed = False
        self._mod_dl_lock = threading.Lock()
        # 把用户的下载加速/线路偏好装进 fastnet（只在下载时生效，用完即放）
        try:
            from ... import fastnet

            fastnet.set_policy(getattr(self.config, "download_boost", "auto"))
            fastnet.set_line_mode(getattr(self.config, "download_line", "auto"))
            # GitHub 镜像源（2026-11-18）：""=自动 / "direct"=仅直连 / 某镜像域名=优先用它
            fastnet.set_mirror(getattr(self.config, "download_mirror", ""))
            # 代理：VPN 只对浏览器生效时，程序这边得单独配（用户 2026-10-02 实测确认）
            fastnet.set_proxy(getattr(self.config, "download_proxy", ""))
            if fastnet.proxy_in_use():
                launcher._append_log(self.config, f"下载代理: {fastnet.proxy_in_use()}")
        except Exception:  # noqa: BLE001
            pass
        # **构造函数必须快**：窗口是在它返回之后才创建的，这里做任何全盘扫描都会让
        # "加载页"迟迟不出现（用户要求"所有情况都要尽早展示加载页面"）。于是所有
        # 重活（深探测、清理上次更新残留）挪到后台预热线程：前端先看到加载页，
        # 预热完成后再刷新一次即可（2026-10-01 改）。
        #
        # 2026-10-01 追加修复（实测从零启动窗口要 9.8 秒）：预热里的全盘扫描会和
        # WebView2 初始化抢磁盘与 GIL —— 有 config 时 autofill 直接跳过探测所以很快，
        # 从零时才真扫，正好卡在 webview.start() 里。现在预热先等前端首屏就绪
        # （ui_ready()）再动手，最多等 15 秒。
        self._warm_done = False
        # 未读的"公告"（info/warning）：后台预热拉到、由 get_state 带给前端弹一次。
        # **异常状态预警（critical）不走这里** —— 它由 prelaunch_alerts() 在点「一键启动」时
        # 现拉现弹（每次都弹、强制停留，用户 2026-09-30 要求）。
        self._announcements: list[dict[str, Any]] = []
        self._ui_ready = threading.Event()
        # Mod 备份仓的后台状态（去重：同一时刻只跑一个打包任务）
        self._modbackup_lock = threading.Lock()
        self._modbackup_running = False
        # Mod 库开关 → 同步 EFMI Mods 目录（2026-11-16）：同一时刻只允许一次同步，
        # 用户连点开关时后一次直接返回"还在同步"，别让两次 stage 互相踩。
        self._apply_lock = threading.Lock()
        self._warm_up_thread: threading.Thread | None = None
        # 「本管理器」自己那条版本检查的后台闸门（2026-11-05）：首屏只读缓存缓存，
        # 过期时由下面这个后台线程去拉 —— **同一时刻只允许一个**。
        self._update_checking = False
        self._update_check_wanted = False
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
        # ★★ **内存里有未落盘的改动时，绝不重新加载**（2026-10-06）。
        #    此刻磁盘上那份**必然比内存旧**；reload 会把刚改的值整份丢掉，
        #    紧接着 save() 再把旧值写回去 —— 用户看到的就是"关掉之后过一会又自己打开"。
        #    （`AppConfig` 在字段被赋值时置位、save() 成功时清除。）
        if getattr(self._config, "has_unsaved_changes", None) and self._config.has_unsaved_changes():
            return self._config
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
        """统一面板状态（设置页滑块 / 首屏提示共用一套判据）。

        2026-11-29 起面板默认由**外部覆盖层**承载，旧 addon 判据只在回退成
        `panel_backend="reshade"` 时用。前端只看 `ready` 与 `message` 两个字段，
        所以两种载体都在这里补齐，避免前端改三处。
        """
        backend = str(getattr(self.config, "panel_backend", "overlay") or "overlay").strip().lower()
        if backend == "overlay":
            from ... import overlay_host

            html = overlay_host.overlay_html_path()
            hotkey = str(getattr(self.config, "panel_hotkey", "") or overlay_host.DEFAULT_HOTKEY)
            if not bool(getattr(self.config, "panel_enabled", True)):
                return {
                    "backend": "overlay",
                    "enabled": False,
                    "ready": False,
                    "possible": False,
                    "reason": "面板开关已关闭",
                    "path": str(html),
                    "hotkey": hotkey,
                    "message": "统一面板已关闭（重启管理器后不再创建）",
                    "addon_present": False,
                    "actions_present": (self.config.controller_dir / "actions.tsv").is_file(),
                }
            ready = html.is_file()
            return {
                "backend": "overlay",
                "ready": ready,
                "possible": ready,
                "reason": "" if ready else f"缺前端产物：{html}",
                "path": str(html),
                "hotkey": hotkey,
                "message": (
                    f"统一面板走游戏内覆盖层：游戏运行时按 {hotkey} 呼出"
                    if ready else f"统一面板没构建（缺 {html}）"
                ),
                "addon_present": False,
                "actions_present": (self.config.controller_dir / "actions.tsv").is_file(),
            }
        if backend == "off":
            return {
                "backend": "off",
                "ready": False,
                "possible": False,
                "reason": "已关闭",
                "message": "统一面板已关闭（panel_backend=off）",
            }
        status = reshade_integration.panel_status(self.config)
        status["backend"] = "reshade"
        status["message"] = (
            "统一面板（ReShade 内）已就位"
            if status.get("ready")
            else f"统一面板（ReShade 内）不可用：{status.get('reason') or '未部署'}"
        )
        return status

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
        只有点过「生成控制器」才存在）退到最近的已存在上级目录再打开，并回一句说明 ——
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
        选中 0 个，但是启动提示崩溃风险」）：`selected_mods` 是**上次**的勾选快照，库里
        的文件被人手动删了就再也对不上；界面按扫描结果渲染 → 显示"选中 0 个"，可
        `runtime\\_state\\mod_conflicts.json` 里还躺着上一次算的冲突 → 启动前照样弹窗。

        代价说明：只改**勾选**与控制器自己的 staging 产物，**绝不碰 Mod 库**（数据安全红线）。
        """
        # ⚠ 必须先丢掉 Mod 列表缓存：`self._mods()` 是按扫描结果缓存的，用户手动删库
        #   文件不会让它失效 —— 拿旧缓存比对等于什么都没清（这正是这个 bug 隐蔽的地方）。
        self._invalidate_mods()
        try:
            existing = {mod.id for mod in self._mods()}
        except Exception:  # noqa: BLE001 - 扫描失败就当没有可清理的
            return []
        current = [str(item) for item in (self.config.selected_mods or [])]
        kept = [item for item in current if item in existing]
        dropped = [item for item in current if item not in existing]
        # 第二种现场（2026-10-01 一份真实反馈的诊断包）：**Mod 库里一个都没有**，
        # 可 `EFMI\Mods` 里还躺着一堆上次生成的 `MC_*` —— 自检拿它们互相一比就报
        # "Mod 资源冲突"，启动前弹窗，用户看到的是"我库里没有皮肤也报错"。
        # 所以除了勾选，还要看 staging 跟当前选择是否还对得上。
        stale = self._stale_staging(set(kept))
        if not dropped and not stale:
            return []
        if dropped:
            self.config.selected_mods = kept
            try:
                self.config.save()
            except (OSError, ValueError):
                pass
            launcher._append_log(
                self.config,
                f"勾选清理：Mod 库里有 {len(dropped)} 个勾选项已经不存在（文件被删/改名）"
                f"→ 已从勾选里去掉；剩余 {len(kept)} 个",
            )
        if stale:
            launcher._append_log(
                self.config,
                f"staging 与当前选择不一致：{len(stale)} 个上次生成的 MC_* 还留在 "
                f"{self.config.staging_mods_path}（库里已没有对应 Mod）→ 一起收掉",
            )
        # 旧的冲突结论不再对应当前这套 Mod → 作废，否则会被当成"仍然有风险"
        try:
            diagnostics.mod_conflict_state_path(self.config).unlink()
        except OSError:
            pass
        # staging 必须跟选择对齐：库里的文件被删了，可 `MC_<它>` 还在 Mods 里 —— 那份
        # 产物照样会被 EFMI 加载，于是"界面上没这个 Mod、游戏里却还在"。
        try:
            result = activation.stage_and_prepare(
                self.config.library_path,
                self.config.staging_mods_path,
                self.config.runtime_path,
                selected_ids=kept,
                prefer_internal_dependencies=self.config.prefer_internal_dependencies,
            )
            launcher._append_log(
                self.config,
                "已按剩下的勾选重建 staging（未勾选时清空；Mod 库未动）",
            )
            kept_manual = [str(name) for name in (result.get("kept_manual") or [])]
            if kept_manual:
                # 数据安全：这些是**用户自己**放进 Mods 的目录，我们一律不动，但要说出来
                launcher._append_log(
                    self.config,
                    f"保留 {len(kept_manual)} 个不是控制器生成的目录（你自己放进 Mods 的）："
                    + "、".join(kept_manual[:6])
                    + ("…" if len(kept_manual) > 6 else ""),
                )
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"重建 staging 失败（已跳过）: {exc}")
        self._invalidate_mods()
        return dropped

    def _stale_staging(self, kept_ids: set[str]) -> list[str]:
        """staging 里那些**与当前勾选对不上**的 `MC_*` 目录名（空勾选时 = 全部）。"""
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
        if not current:
            return []
        if not kept_ids:
            return current
        try:
            expected = {
                f"MC_{core.safe_name(mod.group)}_{core.safe_name(mod.name)}"
                for mod in self._mods()
                if str(mod.id) in kept_ids
            }
        except Exception:  # noqa: BLE001 - 反查失败就不动 staging（宁可留着）
            return []
        return [name for name in current if name not in expected]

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

    def _native_file_dialog(self, directory: bool, title: str = "",
                            file_types: tuple[str, ...] = ()) -> dict[str, Any]:
        """用 **pywebview 的系统原生对话框**选路径。

        返回 `{"ok": True, "path": …}` / `{"ok": False, "cancelled": True}` /
        `{"ok": False, "message": …}`。

        ⚠️ **为什么统一到这条路**（2026-10-03 用户报「mod 库的浏览点了没反应」）：
        `tkinter` 被 `scripts/build_exe.py` 排除在打包之外（实测 exe 里
        `tkinter`/`_tkinter` 各 0 次）⇒ 任何用 tkinter 的选择框在正式版里**必然失效**。
        原生对话框不依赖 tkinter、也不要新依赖。所有"选路径"的地方都走这里，
        别再各写一套（`choose_mod_backup_dir` 之前已经单独实现过一遍）。
        """
        try:
            import webview  # type: ignore
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"当前环境没有 pywebview（{exc}），请直接把路径填进输入框"}
        window = getattr(self, "_window", None)
        if window is None:
            try:
                windows = list(getattr(webview, "windows", []) or [])
                window = windows[0] if windows else None
            except Exception:  # noqa: BLE001
                window = None
        if window is None:
            return {"ok": False, "message": "窗口还没就绪，请直接把路径填进输入框"}
        dialog_type = webview.FOLDER_DIALOG if directory else webview.OPEN_DIALOG
        # `file_types`（2026-10-05 加）：换预览图时**只列图片**，别让用户在一堆 dll 里翻。
        # pywebview 对空元组不保证兼容 ⇒ 只在真的有过滤条件时才带这个关键字。
        kwargs: dict[str, Any] = {"allow_multiple": False}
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
            return {"ok": False, "message": f"打开选择框失败：{exc}"}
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
            return {"ok": False, "message": "只支持 http/https 链接"}
        try:
            webbrowser.open(url)
            launcher._append_log(self.config, f"打开链接: {url}")
            return {"ok": True, "url": url}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": str(exc)}

    def _dep_busy_result(self, wanted: str) -> dict[str, Any] | None:
        """有别的下载任务在跑时，给"想开始新任务"的入口一个**明确的拒绝**（没有就返回 None）。

        ⚠️ 2026-10-16 修（反馈者报「更新不了」，诊断包 20261015-233155）：
        这些入口原来一律写成
        `if self._dep_task and self._dep_task.get("running"): return self.get_dependency_progress()`
        —— **静默返回另一个任务的进度**。对用户来说那等于"点了没反应"，而且更坏：
        点「程序更新」时若组件更新正在跑，徽章会拿**组件任务**的进度当自更新的进度，
        结束后又按「已下载」收尾（前端判据是消息里含"完成"，而组件任务正常结束的消息
        正是"完成"），于是出现「提示更新包已下载 → 其实什么都没下 → 程序还是旧版、
        还提示有新版」，而**日志里一个字都没有**（该反馈者的 `_update` 目录里也确实只有
        `last_check.json`，没有载荷、没有 `applied.json`）。
        现在改成：如实拒绝 + 落日志，让前端能明确告诉用户"先把正在跑的下载等完"。
        """
        task = self._dep_task or {}
        if not task.get("running"):
            return None
        if task.get("app_update"):
            what = "在更新程序自身"
        elif task.get("full"):
            what = "在一键更新全部组件"
        else:
            what = "在下载组件 / 依赖"
        message = f"程序当前{what}，等它结束后再{wanted}。"
        launcher._append_log(self.config, f"下载任务：{wanted}被拒绝 —— {message}")
        return {
            "ok": False,
            "busy": True,
            "running": True,
            "app_update": bool(task.get("app_update")),
            "percent": float(task.get("percent") or 0.0),
            "message": message,
        }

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
        if not any(fsutil.is_within(root, target) for root in allowed):
            return {"ok": False, "message": f"出于安全考虑，只允许打开本程序自己的目录：{target}"}
        if target.is_file() and target.suffix.lower() in exec_suffixes:
            return {"ok": False,
                    "message": f"出于安全考虑，不直接运行可执行文件：{target.name}（请用对应功能按钮）"}
        # 全程不允许出现 cmd / 控制台黑窗（用户硬要求）：Popen 也要带 CREATE_NO_WINDOW。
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
            "staging": str(self.config.staging_mods_path),
            "runtime": str(self.config.runtime_path),
            "controller": str(self.config.controller_dir),
            "reshade": str(self.config.reshade_runtime_path),
        }
