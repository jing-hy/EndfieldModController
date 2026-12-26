# SPDX-License-Identifier: AGPL-3.0-only
r"""游戏目录里"我们会覆盖的系统模块"的**原版基线**（备份 / 核对 / 官方清单接口）。

## 为什么要有这个模块（2026-12-02）

用户机器上反复出现同一类事故：把 ~BT~<游戏目录>\d3dcompiler_47.dll~BT~ / ~BT~vulkan-1.dll~BT~
换成 loader proxy（乳摇 / Poser 的底座），或者把 proxy 的 ~BT~.bak~BT~ 当成"游戏原版"再还原回去
—— 结果游戏目录里永久没有**游戏自带**的那两份，游戏起不来；而且谁都说不清"原版长什么样"。

现在这套机制只回答三件事，且**不猜**：

1. **基线是什么**：~BT~capture()~BT~ 把游戏目录里那份原样复制到 ~BT~<数据根>\game_original\~BT~，
   记下 size / sha256 / mtime，外加**游戏版本锚点**（~BT~game_files~BT~ / ~BT~verify_files~BT~ 的 md5+size）。
2. **现在对不对**：~BT~preflight()~BT~ 每次一键启动前跑一遍：锚点没变就不动；锚点变了（游戏更新过）
   就用当前文件刷新基线；当前文件是**我们铺的 proxy** 则只报不动。
3. **官方怎么说**：~BT~official_manifest()~BT~ 读外部导入的官方清单（~BT~<数据根>\game_original\official.json~BT~）。
   ⚠️ **拿不到官方数据时状态是 ~BT~official_unknown~BT~，任何调用方都不得据此判定"通过"**。

## 红线条（与 ~BT~game_clean~BT~ 同一套）

* 只增不删：刷新基线前把旧的整份移到 ~BT~_prev\<stamp>\~BT~（只留最近一份，可回退一步）。
* 不拿 System32 冒充原版：~BT~_prev~BT~/基线里的文件一律以 **sha256** 认定，大小只做快速筛。
* 判"是不是我们铺的 proxy"用**内容标记 + 随包 proxy 的 sha256 白名单**，
  **不再用"小于 200 KB 就是 proxy"**（本次事故就是这条判据放过了 1.7 MB 的 System32 版）。

---

分层（2026-12-12 v2 重构 · 卡 #35「游戏原版基线」）：

~BT~~BT~~BT~text
usecases/baseline/          顺序与判断（基线是什么、现在对不对、官方怎么说、怎么补）
        ↓ 只依赖
usecases/baseline/ports.py  端口（Protocol）
        ↑ 实现
baseline/                   怎么动手（常量 / 文件与清单 / 官方接口 / 检测 / 随包快照）
adapters/baseline_ports.py  薄转发，零判断
本文件                      组合根：注入端口，其余全是转发
~BT~~BT~~BT~

本文件是 **20 多个调用点与 4 个测试文件按名字取用的旧入口**：名字一漂就变成运行时
AttributeError，所以这里只做三件事 —— **re-export、注入端口、把旧签名对齐**。

⚠️ 打桩点分两类（既有测试与发版脚本按本模块属性打桩，行为一律不许变）：

* **接口层原语**：~BT~_official_opener~BT~。运行时真正取用它的是
  ~BT~endfieldmodcontroller.baseline.upstream~BT~ —— 打桩要打在那里（本模块只是同一个对象）；
* **组合根注入**：~BT~read_candidate_snapshot~BT~ / ~BT~download_official_file~BT~ / ~BT~fetch_official~BT~ /
  ~BT~official_probe~BT~ / ~BT~candidate_files~BT~ —— 下面的 wrapper 把它们**作为参数注入**用例层，
  所以打在本模块上面照样生效（与 ~BT~game_clean~BT~ 的 ~BT~audit~BT~ / ~BT~backup_and_clean~BT~ 同一套打法）。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.baseline_ports import build_ports as _build_ports
from .baseline import snapshot as _snapshot
from .baseline import upstream as _upstream
from .baseline.constants import (  # noqa: F401
    ANCHOR_FILES,
    BASE_DIR_NAME,
    BASE_PROXY_MODULES,
    CANDIDATE_FILES,
    FILES_DIR_NAME,
    MANIFEST_NAME,
    NVNGX_MODULE,
    OFFICIAL_APPCODE,
    OFFICIAL_BASE,
    OFFICIAL_CANDIDATES_NAME,
    OFFICIAL_CHANNEL,
    OFFICIAL_NAME,
    OFFICIAL_SUB_CHANNEL,
    OFFICIAL_TIMEOUT,
    PREV_DIR_NAME,
)
from .usecases.baseline import anchors as _anchors
from .usecases.baseline import candidates as _candidates
from .usecases.baseline import capture as _capture
from .usecases.baseline import official as _official
from .usecases.baseline import paths as _paths
from .usecases.baseline import repair as _repair
from .usecases.baseline import status as _status

#: 日志回调（与既有模块的 `log=` 约定一致）。
Log = Callable[[str], None] | None

#: 纯路径推导（**同一对象**，patch 与状态共享才不会失真）。
base_dir = _paths.base_dir
manifest_path = _paths.manifest_path
official_path = _paths.official_path
files_dir = _paths.files_dir
managed_modules = _paths.managed_modules
_file_entry = _paths.file_entry

#: 接口层原语（名字沿用拆包前，发版脚本与测试按旧名取用）。
official_file_url = _upstream.official_file_url
official_probe = _upstream.probe
_official_opener = _upstream._official_opener
candidate_snapshot_path = _snapshot.snapshot_path
read_candidate_snapshot = _snapshot.read_snapshot
_official_index = _official.official_index
_official_coverage = _official.official_coverage
_compare_official = _official.compare_official
_classify = _status.classify


def _log(log: Log, message: str) -> None:
    if log:
        log(message)


def _ports():
    """组合根：注入一组端口。"""
    return _build_ports()


# ── 路径与锚点（纯推导；旧签名只吃一个参数，这里对齐）────────────────────
def game_dir(config: Any) -> Any:
    """用户**实际在玩**的那份游戏目录（与 `game_clean.audit` 同一口径）。"""
    return _paths.game_dir(_ports(), config)


def anchors(game: Any) -> dict[str, dict[str, Any]]:
    """游戏版本锚点：`game_files` / `verify_files` 的 size + md5（不存在则 absent）。"""
    return _anchors.anchors(_ports(), game)


# ── 基线读写 ────────────────────────────────────────────────────────────
def read_manifest(config: Any) -> dict[str, Any] | None:
    """读当前基线（读不出来 = 没有基线，调用方据此走"没基线"分支）。"""
    return _capture.read_manifest(_ports(), config)


def capture(config: Any, *, reason: str = "manual", log: Log = None) -> dict[str, Any]:
    """采集/刷新基线（**任一受管文件像 proxy 就整体放弃**，不改动现有基线）。"""
    return _capture.capture(_ports(), config, reason=reason, log=log)


def purge_legacy_backup(config: Any, *, log: Log = None) -> dict[str, Any]:
    """删掉旧的本地备份副本（files 目录 + manifest.json）；official.json 不动。"""
    return _capture.purge_legacy_backup(_ports(), config, log=log)


# ── 官方清单 ────────────────────────────────────────────────────────────
def read_official(config: Any) -> dict[str, Any] | None:
    """读外部导入的官方清单（`official.json`）。不存在返回 None。"""
    return _official.read_official(_ports(), config)


def import_official(config: Any, path: Any) -> dict[str, Any]:
    """导入一份官方清单 JSON（只校验结构，不联网）。"""
    return _official.import_official(_ports(), config, path)


def fetch_official(config: Any, *, timeout: int = OFFICIAL_TIMEOUT,
                   log: Log = None) -> dict[str, Any]:
    """从官方接口拉最新版本信息，写 official.json（**只由设置页那个按钮触发**）。"""
    return _official.fetch_official(_ports(), config, timeout=timeout, log=log)


# ── 状态与核对 ──────────────────────────────────────────────────────────
def status(config: Any) -> dict[str, Any]:
    """给 UI / 诊断包看的一眼状态（只看官方基线）。"""
    return _status.status(_ports(), config)


def preflight(config: Any, *, log: Log = None) -> dict[str, Any]:
    """一键启动前的核对（**只读、绝不联网、不写任何文件**）。

    没有官方基线时如实返回 `official_unknown` —— 那是"不知道"，不是"通过"。
    """
    return _status.preflight(_ports(), config, log=log)


def summary_lines(config: Any) -> list[str]:
    """诊断包 `summary.txt` 用的一小段（只读，不触发采集）。"""
    return _status.summary_lines(_ports(), config)


# ── 修复 ────────────────────────────────────────────────────────────────
def plan_repair(config: Any, *, log: Log = None,
                timeout: int = OFFICIAL_TIMEOUT) -> dict[str, Any]:
    """核对「游戏目录 vs 官方」，产出一份可执行的修复计划（**先只读，不改文件**）。"""
    return _repair.plan_repair(
        _ports(), config, log=log, timeout=timeout,
        fetch=lambda cfg, **kw: fetch_official(cfg, **kw),
        probe=lambda url, **kw: official_probe(url, **kw),
        candidates=lambda cfg: candidate_files(cfg),
    )


def download_official_file(config: Any, relpath: str, *, timeout: int = 120,
                           log: Log = None, expected_size: int = 0,
                           cancel_check: Callable[[], bool] | None = None,
                           on_progress: Callable[[int, int], None] | None = None) -> dict[str, Any]:
    """把官方 CDN 上的某个文件下载回来（**先写临时文件、校验通过再原子替换**）。"""
    return _repair.download_official_file(_ports(), config, relpath, timeout=timeout,
                                          log=log, expected_size=expected_size,
                                          cancel_check=cancel_check,
                                          on_progress=on_progress)


def restore_module(config: Any, relative: str, *, log: Log = None) -> dict[str, Any]:
    """用**可信基线**把某个受管文件放回游戏目录（参数是相对游戏目录的完整路径）。"""
    return _repair.restore_module(
        _ports(), config, relative, log=log,
        download=lambda cfg, rel, **kw: download_official_file(cfg, rel, **kw),
    )


# ── 候选清单与随包快照 ──────────────────────────────────────────────────
def candidate_files(config: Any) -> list[str]:
    """要核对的文件清单：固定候选 + 从随包 assets 里扫到的 dll 名。"""
    return _candidates.candidate_files(_ports(), config)


def candidate_snapshot_entry(relative: str) -> dict[str, Any] | None:
    """快照里这个**相对路径**的官方结论（exists / size）；没有记录返回 None。

    快照由 scripts/check_official_candidates.py 在发版前联网刷新，运行时只读、不联网。
    """
    return _candidates.candidate_snapshot_entry(
        _ports(), relative, snapshot=lambda: read_candidate_snapshot())


__all__ = [
    "ANCHOR_FILES", "BASE_DIR_NAME", "BASE_PROXY_MODULES", "CANDIDATE_FILES",
    "FILES_DIR_NAME", "Log", "MANIFEST_NAME", "NVNGX_MODULE", "OFFICIAL_APPCODE",
    "OFFICIAL_BASE", "OFFICIAL_CANDIDATES_NAME", "OFFICIAL_CHANNEL", "OFFICIAL_NAME",
    "OFFICIAL_SUB_CHANNEL", "OFFICIAL_TIMEOUT", "PREV_DIR_NAME",
    "_classify", "_compare_official", "_file_entry", "_log", "_official_coverage",
    "_official_index", "_official_opener", "_ports", "anchors", "base_dir",
    "candidate_files", "candidate_snapshot_entry", "candidate_snapshot_path", "capture",
    "download_official_file", "fetch_official", "files_dir", "game_dir",
    "import_official", "managed_modules", "manifest_path", "official_file_url",
    "official_path", "official_probe", "plan_repair", "preflight",
    "purge_legacy_backup", "read_candidate_snapshot", "read_manifest", "read_official",
    "restore_module", "status", "summary_lines",
]
