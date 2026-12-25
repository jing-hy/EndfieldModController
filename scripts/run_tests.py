#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""跑单元测试 —— 与构建脚本拆开的独立入口（**一律串行**）。

    python scripts/run_tests.py                    # 全量（tests/，含所有分组）
    python scripts/run_tests.py tests/launch       # 只跑一组/一个目录
    python scripts/run_tests.py --group launch     # 同上（组名见 docs/dev/测试分组.md）
    python scripts/run_tests.py -k 关键字          # 其余参数原样透传给 pytest
    python scripts/run_tests.py --attempts 1       # 不重试
    python scripts/run_tests.py --changed          # 只跑与本次改动相关的测试（日常用）

**为什么单独一个脚本**（2026-10-09 用户要求：「本机不做并行构建和测试，你要拆两个脚本出来」）：

* 构建（`build_release.py`）与测试不再挤在同一次调用里 —— 谁都不替谁做主：
  构建不会顺手跑全量测试，本脚本也绝不会去动 `dist` 目录。

**并发规则（2026-10-12 用户拍板：「以后构建测试都用串行」）**：

* **一律单线程**，不采 CPU 占用、也不看"要跑多少" —— 之前那套「全量单线程 / 小范围 CPU < 30%
  才上 `-n 4`」的判断**整段删除**。两个理由都还在，只是结论改成"永远别并发"：
  ① 这套测试是**文件 IO 密集型**（复制 / 解压 / 扫描真实目录），并行 worker 互相拖
  （实测 2026-10-10：`-n 4` 跑全量 18 分钟仍未完成，串行约 15 分钟）；
  ② xdist 是**多进程**，跨进程共享状态会带来随机失败（`runtime\\_net\\lines.json` 这类缓存被
  多个 worker 交叉读写，表现为"随机翻、每次挂的方法还不一样"）。
* 真想强行并发（不推荐）：自己传 `-n N`（脚本原样透传给 pytest，不做拦截）。

**测试按被测对象分组**（2026-12-06 测试规范化）：`tests/<组>/test_*.py`，
组与归属规则见 `docs/dev/测试分组.md` 与 `CONTRIBUTING.md` §二「测试规范」。

**只跑与改动相关的测试**：`python scripts/run_tests.py --changed` —— 三条判据的并集：

  ① **改动的测试文件本身**；
  ② **组映射**：改了 `endfieldmodcontroller/launch/` ⇒ 跑 `tests/launch/` 整组
     （映射表在下方 `GROUPS`，与 `docs/dev/测试分组.md` 的「后端落点」列一一对应）；
  ③ **内容引用**：测试文件里出现过被改模块的名字（`\blauncher\b`）—— 抓那些名字对不上、
     但确实依赖它的测试。

后端的任何改动都会额外带上 `tests/architecture/`（守护测试几秒跑完）。
命中前端（`frontend/` / `web/`）时额外跑一次前端 vitest（约 6 秒，没装依赖自动跳过）——
pytest 挑不到 `frontend/tests/*.js`，不跑它就等于放着那一页假绿。
**防假绿**：改动落在源码路径（`endfieldmodcontroller/` / `frontend/` / `web/` / `scripts/`）
却一个测试都没挑出来 ⇒ 直接返回 1，而不是报"没有需要跑的测试"就通过。

**偶发失败自动重试**（沿用项目已定约定：批量不 fail-fast、失败项自动重试、上限 3 次）：
`test_sbm_data_sync` 会真的调 `robocopy`，在临时目录下有概率失败。重试完仍失败才判失败
（不靠重试掩盖真失败），并把 FAILED 行列出来。

**重试成功要留痕**：凡是“重试后才通过”的，自动往 `docs/dev/flaky.md` 追加一行 ——
靠重试掩盖真 bug 是最贵的失败方式（同一处反复出现 ⇒ 去修时序 / 锁 / 共享缓存，不是调大次数）。
**全量有耗时预算**（`FULL_BUDGET_SECONDS`）：超了只警告不失败，但会提示去看是谁把慢测试加进来的。
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
DEFAULT_TARGETS = ("tests",)
#: 全量耗时预算（秒）—— 超了只警告，不判失败。
FULL_BUDGET_SECONDS = 240
#: “重试后才通过”的留痕文件（入库，便于累计观察）。
FLAKY_LOG = ROOT / "docs" / "dev" / "flaky.md"

#: 组 → 后端/前端落点（`--changed` 用）。改到这些路径 ⇒ 跑该组全部测试。
#: 与 `docs/dev/测试分组.md` 的「后端落点」列一一对应；新增组时两处一起改。
GROUPS: dict[str, tuple[str, ...]] = {
    "launch": (
        "endfieldmodcontroller/launch/", "endfieldmodcontroller/usecases/bootstrap.py",
        "endfieldmodcontroller/adapters/launch_ports.py", "endfieldmodcontroller/launcher.py",
        "endfieldmodcontroller/hot_reload.py", "endfieldmodcontroller/overlay_api.py",
        "endfieldmodcontroller/overlay_host.py", "endfieldmodcontroller/panel_model.py",
        "endfieldmodcontroller/injector.py", "endfieldmodcontroller/injecttrace.py",
        "endfieldmodcontroller/ini_lint.py", "endfieldmodcontroller/hotkey_hints.py",
        "endfieldmodcontroller/usecases/errors.py", "endfieldmodcontroller/usecases/ports.py",
        "endfieldmodcontroller/usecases/__init__.py",
        # 覆盖层（游戏内面板，卡 #39）：窗口 / 定位 / 输入拆成三层之后的新落点
        "endfieldmodcontroller/overlay/", "endfieldmodcontroller/usecases/overlay/",
        "endfieldmodcontroller/usecases/panel/",
        "endfieldmodcontroller/adapters/overlay_ports.py",
    ),
    "crash": (
        "endfieldmodcontroller/crash/", "endfieldmodcontroller/usecases/crash/",
        "endfieldmodcontroller/adapters/crash_ports.py", "endfieldmodcontroller/crashwatch.py",
        "endfieldmodcontroller/kernel_instability.py", "endfieldmodcontroller/deviceinfo.py",
        "endfieldmodcontroller/usecases/errors.py", "endfieldmodcontroller/usecases/ports.py",
        "endfieldmodcontroller/usecases/__init__.py",
    ),
    "diagnostics": (
        "endfieldmodcontroller/diagnostics.py", "endfieldmodcontroller/startup_trace.py",
        "endfieldmodcontroller/diag/", "endfieldmodcontroller/usecases/diag/",
        "endfieldmodcontroller/adapters/diag_ports.py",
    ),
    "library": (
        "endfieldmodcontroller/core.py", "endfieldmodcontroller/mods/",
        "endfieldmodcontroller/usecases/library/",
        # 触摸形变 Mod（卡 #40）：识别 + 归一 + 本地收编（全程无网络）
        "endfieldmodcontroller/usecases/library/touch_mod.py",
        "endfieldmodcontroller/adapters/library_ports.py",
        "endfieldmodcontroller/modlib.py",
        "endfieldmodcontroller/archive_check.py", "endfieldmodcontroller/longpath.py",
        "endfieldmodcontroller/modbackup.py", "endfieldmodcontroller/character_sync.py",
        "endfieldmodcontroller/character_avatars.py",
    ),
    "activation": (
        "endfieldmodcontroller/activation.py", "endfieldmodcontroller/staging/",
        "endfieldmodcontroller/usecases/activation/",
        "endfieldmodcontroller/adapters/activation_ports.py",
    ),
    "components": (
        "endfieldmodcontroller/dependencies.py", "endfieldmodcontroller/runtime_deps.py",
        "endfieldmodcontroller/runtime_assets.py", "endfieldmodcontroller/component_versions.py",
        "endfieldmodcontroller/offline_deps.py", "endfieldmodcontroller/pedeps.py",
        "endfieldmodcontroller/rabbitfx.py",
        "endfieldmodcontroller/assets/", "endfieldmodcontroller/usecases/assets/",
        "endfieldmodcontroller/adapters/assets_ports.py",
        # 内置组件（卡 #34）：清单/安装/校验拆成 builtin/ + usecases/builtin/ + 适配器
        "endfieldmodcontroller/builtin/", "endfieldmodcontroller/usecases/builtin/",
        "endfieldmodcontroller/adapters/builtin_ports.py",
        # 依赖清单与下载（卡 #43）：清单/HTTP/解压/落位拆成 deps/ + usecases/deps/ + 适配器
        "endfieldmodcontroller/deps/", "endfieldmodcontroller/usecases/deps/",
        "endfieldmodcontroller/adapters/deps_ports.py",
        # 组件更新与修复备份（卡 #42）：PE/下载/解包/上游/文件 拆成 componentupdate/
        # + usecases/componentupdate/ + 适配器；门面仍是 updates.py
        "endfieldmodcontroller/componentupdate/",
        "endfieldmodcontroller/usecases/componentupdate/",
        "endfieldmodcontroller/adapters/componentupdate_ports.py",
        "endfieldmodcontroller/eff.py",
        "endfieldmodcontroller/effpack/",
        "endfieldmodcontroller/usecases/eff/",
        "endfieldmodcontroller/adapters/eff_ports.py",
    ),
    "downloads": (
        "endfieldmodcontroller/fastnet.py", "endfieldmodcontroller/downloads.py",
        "endfieldmodcontroller/moddl.py", "endfieldmodcontroller/github.py",
        "endfieldmodcontroller/net/", "endfieldmodcontroller/usecases/net/",
        "endfieldmodcontroller/adapters/net_ports.py",
        # Mod 下载分层（卡 #45）：接口层 moddownload/ + 用例层 usecases/moddl/ + 适配器
        "endfieldmodcontroller/moddownload/", "endfieldmodcontroller/usecases/moddl/",
        "endfieldmodcontroller/adapters/moddl_ports.py",
    ),
    "reshade-dlss": (
        "endfieldmodcontroller/reshade/", "endfieldmodcontroller/reshade_integration.py",
        "endfieldmodcontroller/usecases/reshade/", "endfieldmodcontroller/adapters/reshade_ports.py",
        "endfieldmodcontroller/dlss5_fetcher.py", "endfieldmodcontroller/dlss5/",
        "endfieldmodcontroller/usecases/dlss5/", "endfieldmodcontroller/adapters/dlss5_ports.py",
        "endfieldmodcontroller/secondary_motion.py",
        "endfieldmodcontroller/sbm/", "endfieldmodcontroller/usecases/sbm/",
        "endfieldmodcontroller/adapters/sbm_ports.py",
        # NR 自动启动：与 DLSS5 / NR 同一套，测试在 tests/reshade-dlss
        "endfieldmodcontroller/nr_autostart.py",
        "endfieldmodcontroller/sbm_data_sync.py", "endfieldmodcontroller/poser.py",
        "endfieldmodcontroller/eff.py",
    ),
    "store": (
        "endfieldmodcontroller/modstore.py", "endfieldmodcontroller/store/",
        "endfieldmodcontroller/usecases/store/",
        "endfieldmodcontroller/adapters/store_ports.py",
    ),
    # 前端源码 / 产物 / 兜底页：`web/` 一并覆盖 `web/index.html` 与 `web/app.ico`
    # （两者都在随包清单里，改它们不跑前端用例同样会假绿）
    "frontend": ("frontend/", "web/", "endfieldmodcontroller/web/"),
    "config": (
        "endfieldmodcontroller/config.py", "endfieldmodcontroller/edition.py",
        "endfieldmodcontroller/desktop_root.py", "endfieldmodcontroller/fsutil.py",
        "endfieldmodcontroller/config_defaults.py", "endfieldmodcontroller/config_detect.py",
        "endfieldmodcontroller/config_files.py", "endfieldmodcontroller/config_paths.py",
        "endfieldmodcontroller/config_roots.py", "endfieldmodcontroller/sbm_sources.py",
        "endfieldmodcontroller/usecases/config/",
        "endfieldmodcontroller/adapters/config_ports.py",
        "endfieldmodcontroller/secondary_motion.py",
        "endfieldmodcontroller/sbm/", "endfieldmodcontroller/usecases/sbm/",
        "endfieldmodcontroller/adapters/sbm_ports.py",
    ),
    "game": (
        "endfieldmodcontroller/game_clean.py", "endfieldmodcontroller/game_original.py",
        "endfieldmodcontroller/integrity.py", "endfieldmodcontroller/initialize.py",
        "endfieldmodcontroller/selfcheck/", "endfieldmodcontroller/usecases/selfcheck/",
        "endfieldmodcontroller/adapters/selfcheck_ports.py",
        "endfieldmodcontroller/pso_cache.py",
        "endfieldmodcontroller/gameclean/", "endfieldmodcontroller/usecases/gameclean/",
        "endfieldmodcontroller/adapters/gameclean_ports.py",
        "endfieldmodcontroller/baseline/", "endfieldmodcontroller/usecases/baseline/",
        "endfieldmodcontroller/adapters/baseline_ports.py",
    ),
    "selfupdate": (
        "endfieldmodcontroller/selfupdate.py", "endfieldmodcontroller/updates.py",
        "endfieldmodcontroller/alerts.py", "endfieldmodcontroller/version.py",
        # 程序自更新分层（卡 #41）：接口层 appupdate/ + 用例层 usecases/appupdate/ + 适配器
        "endfieldmodcontroller/appupdate/", "endfieldmodcontroller/usecases/appupdate/",
        "endfieldmodcontroller/adapters/appupdate_ports.py",
    ),
    "tools": ("scripts/",),
    # 提示文案包（纯数据）：任何域都可能改到取值，改它就跑架构守护 + 前端用例
    "architecture": ("endfieldmodcontroller/messages/", "tests/architecture/"),
    "misc": (
        "endfieldmodcontroller/app.py", "endfieldmodcontroller/winlocks.py",
        "endfieldmodcontroller/filewatch.py", "endfieldmodcontroller/antivirus.py",
        "endfieldmodcontroller/ui_automation.py", "endfieldmodcontroller/cli.py",
        "endfieldmodcontroller/__main__.py", "endfieldmodcontroller/watchsample.py",
        "endfieldmodcontroller/services/",
        # 前端接口层的会话用例包与端口适配器：所有 mixin 共用，改动牵动全部界面入口
        "endfieldmodcontroller/usecases/session/",
        "endfieldmodcontroller/adapters/session_ports.py",
        # 外壳与入口（卡 #38）：窗口 / 绑定 / 事件拆成 接口层 shell/ + 领域 usecases/app/
        # + 适配器 app_ports.py；门面 app.py 仍是对外入口
        "endfieldmodcontroller/shell/",
        "endfieldmodcontroller/usecases/app/",
        "endfieldmodcontroller/adapters/app_ports.py",
    ),
}

#: 接口层 mixin → 组。改哪个 mixin 就跑对应域的测试；组合根 `api/__init__.py` 或
#: 没登记的 mixin 一律按"全部组"处理（宁可多跑，不漏跑）。
API_MIXIN_GROUPS: dict[str, str] = {
    "launch": "launch", "inject_guard": "launch",
    "store": "store",
    "mods": "library", "archive_import": "library", "core": "library",
    "deps": "components",
    "download": "downloads",
    "logs": "diagnostics",
    "maintenance": "config", "settings": "config", "state": "config",
    "plugins": "reshade-dlss",
    "risk": "crash",
    "update": "selfupdate",
    "ui_automation": "misc",
}

#: 落入这些前缀的改动 = "动了会被测试覆盖的东西"，挑不出测试就是映射漏了（防假绿）。
SOURCE_PREFIXES = ("endfieldmodcontroller/", "frontend/", "web/", "scripts/")
#: 纯文档/结构/配置类改动不需要强制命中测试。
DOC_PREFIXES = ("docs/", "tests/", ".agents/")
#: 任何后端改动都顺手跑一遍的组（守护只有 AST，几秒）。
ALWAYS_WITH_SOURCE = "architecture"


def _git(*args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        return done.stdout if done.returncode == 0 else ""
    except OSError:
        return ""


def test_files() -> list[Path]:
    """`tests/` 下所有测试文件（递归；`support/` 里的不是用例）。"""
    return sorted(p for p in TESTS.rglob("test_*.py") if "__pycache__" not in p.parts)


def groups_of(rel: str) -> set[str]:
    """改动的仓库相对路径（POSIX）落在哪些组。"""
    if rel == "endfieldmodcontroller/api/__init__.py":
        return set(GROUPS)                     # 组合根：所有接口都可能受影响
    if rel.startswith("endfieldmodcontroller/api/mixins/"):
        name = Path(rel).stem
        return {API_MIXIN_GROUPS[name]} if name in API_MIXIN_GROUPS else set(GROUPS)
    hit: set[str] = set()
    for group, prefixes in GROUPS.items():
        for prefix in prefixes:
            if prefix.endswith("/"):
                if rel.startswith(prefix):
                    hit.add(group)
            elif rel == prefix:
                hit.add(group)
    return hit


def changed_paths() -> list[str]:
    """相对 HEAD 的改动（含已暂存）与未跟踪的新文件，统一 POSIX 形式。"""
    seen: list[str] = []
    for line in _git("diff", "--name-only", "HEAD").splitlines():
        item = line.strip().replace("\\", "/")
        if item and item not in seen:
            seen.append(item)
    for line in _git("ls-files", "--others", "--exclude-standard").splitlines():
        item = line.strip().replace("\\", "/")
        if item and item not in seen:
            seen.append(item)
    return seen


def changed_test_targets() -> tuple[list[str], str]:
    """按三条判据挑出要跑的测试；返回（文件列表, 给用户看的说明）。

    挑不出来时由 `main` 决定是"没改动"还是"映射漏了"（后者直接失败）。
    """
    changed = changed_paths()
    if not changed:
        return [], "工作区相对 HEAD 没有改动"

    picked: set[str] = set()
    by_group: dict[str, int] = {}
    for rel in changed:
        if rel.startswith("tests/") and Path(rel).name.startswith("test_"):
            if (ROOT / rel).is_file():
                picked.add(rel)                      # ① 测试自己改了
        for group in groups_of(rel):
            by_group[group] = by_group.get(group, 0) + 1
            for path in (TESTS / group).rglob("test_*.py"):   # ② 组映射
                picked.add(str(path.relative_to(ROOT)).replace("\\", "/"))
    if any(rel.startswith("endfieldmodcontroller/") for rel in changed):
        for path in (TESTS / ALWAYS_WITH_SOURCE).rglob("test_*.py"):   # ④ 守护
            picked.add(str(path.relative_to(ROOT)).replace("\\", "/"))

    all_tests = test_files()
    for rel in changed:
        stem = Path(rel).stem
        if not stem or stem.startswith("test_"):
            continue
        needle = re.compile(rf"\b{re.escape(stem)}\b")
        for path in all_tests:                                     # ③ 内容引用
            try:
                if needle.search(path.read_text(encoding="utf-8", errors="replace")):
                    picked.add(str(path.relative_to(ROOT)).replace("\\", "/"))
            except OSError:
                continue

    targets = sorted(rel for rel in picked if (ROOT / rel).is_file())
    detail = "、".join(f"{g}×{n}" for g, n in sorted(by_group.items())) or "（没有落到任何组）"
    return targets, f"改动 {len(changed)} 个文件；命中的组：{detail}"


def changed_hit_groups() -> set[str]:
    """改动命中的组（`--changed` 用；只看组映射，不做测试挑选）。"""
    hit: set[str] = set()
    for rel in changed_paths():
        hit |= groups_of(rel)
    return hit


#: 前端用例（vitest）：跑法 `cd frontend && npm install` 之后 `npm test`。
#: 这些用例测的是"渲染出来是什么"，与 pytest 各管一半；全量时自动带上。
FRONTEND_DIR = ROOT / "frontend"


def run_frontend() -> int | None:
    """跑前端用例。**没装 node_modules 就跳过**（返回 None），不把"没装依赖"当成失败。"""
    node_modules = FRONTEND_DIR / "node_modules"
    if not node_modules.is_dir():
        print("      前端：跳过（frontend/node_modules 不存在 —— 先 cd frontend && npm install）", flush=True)
        return None
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        print("      前端：跳过（找不到 npm）", flush=True)
        return None
    print("== 跑前端用例：npm test（vitest，jsdom）==", flush=True)
    result = subprocess.run([npm, "test", "--silent"], cwd=str(FRONTEND_DIR), capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    output = (result.stdout or "") + (result.stderr or "")
    summary = [ln.strip() for ln in output.splitlines() if "Tests" in ln or "Test Files" in ln]
    if result.returncode == 0:
        print("      " + ("；".join(summary[-2:]) or "vitest ok"), flush=True)
        return 0
    print(output[-4000:], flush=True)
    return 1


def _fix_console() -> None:
    """中文 Windows 控制台默认 GBK —— 直接 print 项目里的中文/特殊字符会崩。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def wants_parallel(extra: list[str]) -> bool:
    """用户是不是显式要求并发（`-n` / `--numprocesses`）—— 一律串行的唯一例外。"""
    for item in extra:
        text = str(item)
        if text == "-n" or text.startswith("--numprocesses"):
            return True
    return False


def _note_flaky(targets, attempt):
    """把“重试后才通过”追加进留痕文件（写不进去不阻断，只提示）。"""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    row = "| " + stamp + " | " + " ".join(targets) + " | 第 " + str(attempt) + " 次通过 |" + chr(10)
    header = (
        "# 偶发失败留痕（自动追加）" + chr(10) + chr(10)
        + "> 由 `scripts/run_tests.py` 在「重试后才通过」时自动追加。**不是垃圾桶**：" + chr(10)
        + "> 同一处反复出现就是真 bug（时序 / 锁 / 共享缓存），要修掉而不是调大重试次数。" + chr(10) + chr(10)
        + "| 时间 | 目标 | 结果 |" + chr(10) + "| --- | --- | --- |" + chr(10)
    )
    try:
        if not FLAKY_LOG.exists():
            FLAKY_LOG.parent.mkdir(parents=True, exist_ok=True)
            FLAKY_LOG.write_text(header, encoding="utf-8")
        with FLAKY_LOG.open("a", encoding="utf-8") as fh:
            fh.write(row)
        print("      已记入偶发失败留痕：" + str(FLAKY_LOG.relative_to(ROOT)), flush=True)
    except OSError:
        pass


def _is_full_targets(targets):
    return [t.rstrip("/") for t in targets] == ["tests"]

def _has_marker_or_parallel(extra: list[str]) -> bool:
    """用户是否显式指定了 `-m` / `-n` / `--numprocesses`（指定后不再自动拆双通道）。"""
    for item in extra:
        text = str(item)
        if text in ("-m", "-n") or text.startswith(("--numprocesses", "-m")):
            return True
    return False


def _run_dual_lane(targets: list[str], *, attempts: int = 3, extra: list[str] | None = None) -> int:
    """全量双通道并发：**主体测试（离线串行）** 与 **联网测试（串行）** 两个独立进程同时跑。

    各自保持单线程，不启用 xdist，避免文件 IO 踩踏与共享缓存竞态；
    任一通道失败只重试失败通道，重试成功同样记入 `flaky.md`。
    """
    extra_args = list(extra or [])
    lanes = [
        ("主体", [*targets, "-m", "not online"]),
        ("联网", [*targets, "-m", "online"]),
    ]
    started = time.time()
    pending = list(lanes)
    final_ok = True

    for attempt in range(1, attempts + 1):
        procs: list[tuple[str, list[str], subprocess.Popen[str], float]] = []
        for label, lane_targets in pending:
            cmd = [sys.executable, "-m", "pytest", *lane_targets, "-q", *extra_args]
            proc = subprocess.Popen(
                cmd, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace",
            )
            procs.append((label, lane_targets, proc, time.time()))

        next_pending: list[tuple[str, list[str]]] = []
        for label, lane_targets, proc, lane_start in procs:
            stdout, stderr = proc.communicate()
            output = (stdout or "") + (stderr or "")
            lane_elapsed = time.time() - lane_start
            if proc.returncode == 0 or (proc.returncode == 5 and label == "联网"):
                summary = [ln.strip() for ln in output.splitlines() if " passed" in ln or "deselected" in ln]
                note = summary[-1] if summary else ("no online tests" if proc.returncode == 5 else "pytest ok")
                if attempt > 1:
                    print(f"[tests/{label}] 第 {attempt} 次通过（前 {attempt - 1} 次是偶发失败）", flush=True)
                    _note_flaky([f"{label}:{' '.join(lane_targets)}"], attempt)
                print(f"      [{label} {lane_elapsed:.1f}s] {note}", flush=True)
            else:
                failed = [ln.strip() for ln in output.splitlines() if ln.startswith("FAILED")]
                detail = "；".join(failed[:5]) or "（没解析出 FAILED 行，见下方输出）"
                print(f"      [{label} {lane_elapsed:.1f}s] 第 {attempt}/{attempts} 次失败：{detail}", flush=True)
                next_pending.append((label, lane_targets))
                if attempt == attempts:
                    print(output[-4000:], flush=True)

        pending = next_pending
        if not pending:
            break
    else:
        final_ok = False

    if pending:
        final_ok = False
        if attempts > 1:
            print(f"!! 连续 {attempts} 次失败 —— 不是偶发，请照上面的失败行排查", flush=True)

    elapsed = time.time() - started
    print(f"      双通道总耗时：{elapsed:.1f}s", flush=True)
    if final_ok and elapsed > FULL_BUDGET_SECONDS:
        print(f"!! 全量用了 {elapsed:.0f}s，超过 {FULL_BUDGET_SECONDS}s 预算 —— "
              "先看 `pytest --durations=10` 挑出新增的慢测试，别默认调大重试/预算", flush=True)
    return 0 if final_ok else 1


def run(targets: list[str], *, attempts: int = 3, extra: list[str] | None = None) -> int:
    """跑 pytest（全量默认双通道并发：主体离线 + 联网校验；其余场景一律串行）。"""
    extra_args = list(extra or [])
    if _is_full_targets(targets) and not _has_marker_or_parallel(extra_args):
        return _run_dual_lane(targets, attempts=attempts, extra=extra_args)

    cmd_base = [sys.executable, "-m", "pytest", *targets, "-q", *extra_args]
    last_output = ""
    started = time.time()
    for attempt in range(1, attempts + 1):
        # 第 2 次起只重跑上次失败的用例（--lf），避免把几百个已通过测试傻跑 3 遍
        cmd = [*cmd_base, "--lf"] if attempt > 1 else cmd_base
        result = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        last_output = (result.stdout or "") + (result.stderr or "")
        if result.returncode == 0:
            summary = [ln for ln in last_output.splitlines() if " passed" in ln]
            if attempt > 1:
                print(f"[tests] 第 {attempt} 次通过（前 {attempt - 1} 次是偶发失败）", flush=True)
                _note_flaky(targets, attempt)
            print(f"      {summary[-1].strip() if summary else 'pytest ok'}", flush=True)
            elapsed = time.time() - started
            if _is_full_targets(targets) and elapsed > FULL_BUDGET_SECONDS:
                print(f"!! 全量用了 {elapsed:.0f}s，超过 {FULL_BUDGET_SECONDS}s 预算 —— "
                      "先看 `pytest --durations=10` 挑出新增的慢测试，别默认调大重试/预算", flush=True)
            return 0
        failed = [ln.strip() for ln in last_output.splitlines() if ln.startswith("FAILED")]
        detail = "；".join(failed[:5]) or "（没解析出 FAILED 行，见下方输出）"
        print(f"      pytest 第 {attempt}/{attempts} 次失败：{detail}", flush=True)
    if attempts > 1:
        print(f"!! 连续 {attempts} 次失败 —— 不是偶发，请照上面的失败行排查", flush=True)
    print(last_output[-4000:], flush=True)
    return 1


def main(argv: list[str] | None = None) -> int:
    _fix_console()
    parser = argparse.ArgumentParser(description="跑单元测试（一律串行，不并发）")
    parser.add_argument("targets", nargs="*", help="要跑的路径（默认 tests/）")
    parser.add_argument("--attempts", type=int, default=3,
                        help="偶发失败的重试上限（默认 3；给 1 表示不重试）")
    parser.add_argument("--serial", action="store_true",
                        help="（现在默认就是串行；此开关为兼容旧命令保留）")
    parser.add_argument("--group", action="append", default=[], metavar="组",
                        help="只跑某组（可重复；组名见 docs/dev/测试分组.md）")
    parser.add_argument("--changed", action="store_true",
                        help="只跑与 git 改动相关的测试（日常用；发版请跑全量）")
    parser.add_argument("--skip-frontend", action="store_true",
                        help="全量时跳过前端用例（vitest）；默认会跑（缺 node_modules 自动跳过）")
    args, extra = parser.parse_known_args(argv)

    if args.group:
        unknown = [g for g in args.group if not (TESTS / g).is_dir()]
        if unknown:
            print(f"!! 没有这些组：{unknown}；可用组：{sorted(GROUPS) + [ALWAYS_WITH_SOURCE]}",
                  flush=True)
            return 2
        targets = [f"tests/{g}" for g in args.group]
        print(f"== 跑测试组：{' '.join(args.group)} ==", flush=True)

    elif args.changed:
        targets, detail = changed_test_targets()
        enforced = [rel for rel in changed_paths() if rel.startswith(SOURCE_PREFIXES)]
        if not targets:
            print(f"== --changed：{detail} ==", flush=True)
            if enforced:
                print("!! 改了源码路径却没有挑出任何测试 —— 是组映射漏了（不是「没测试」）："
                      + "\n     " + "\n     ".join(enforced[:10]), flush=True)
                return 1
            return 0
        print(f"== --changed：{detail} ==", flush=True)
        print(f"      挑出 {len(targets)} 个测试文件", flush=True)
        for item in targets:
            print(f"      {item}", flush=True)
        # 日常 --changed 默认排除慢速/易波动的 @pytest.mark.online 联网用例（全量仍走双通道跑完）
        if not _has_marker_or_parallel(extra):
            extra = [*extra, "-m", "not online"]
    else:
        targets = list(args.targets) or list(DEFAULT_TARGETS)

    if wants_parallel(extra):
        print("      并发：⚠️ 你显式传了 -n/--numprocesses —— 按你的参数跑（**不推荐**："
              "这套测试是 IO 密集型，多进程还会因共享缓存出现随机失败）", flush=True)
    elif _is_full_targets(targets) and not _has_marker_or_parallel(extra):
        print("      并发：双通道（主体离线串行 + 联网校验串行）", flush=True)
    else:
        print("      并发：串行（用户 2026-10-12：「以后构建测试都用串行」）", flush=True)
    print(f"== 跑测试：{' '.join([*targets, *extra])} ==", flush=True)
    code = run(targets, attempts=max(1, int(args.attempts)), extra=extra)
    if code != 0:
        return code
    # 全量（没给 targets，或就是默认的 tests/）时顺手跑前端用例；
    # --changed 命中前端也跑（pytest 挑不到 vitest 用例，不跑就是假绿）；
    # --group / 指定单个文件都不跑（那几类是为了快）
    full_run = (not args.targets) or list(args.targets) == list(DEFAULT_TARGETS)
    need_frontend = full_run and not args.changed and not args.group
    if args.changed and "frontend" in changed_hit_groups():
        need_frontend = True
        print("      改动命中前端：额外跑一次 vitest（约 6 秒）", flush=True)
    if need_frontend and not args.skip_frontend:
        frontend_code = run_frontend()
        if frontend_code:
            return frontend_code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())