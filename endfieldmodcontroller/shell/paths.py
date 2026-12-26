# SPDX-License-Identifier: AGPL-3.0-only
"""外壳的路径原语：只读资源根、主页面、数据根、锁文件位置。

只回答"在哪"：选哪个页面、数据根能不能建，都在 `usecases/app/`。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def resource_root() -> Path:
    """**只读资源**（web/ 等）的根目录。

    与 `config.PROJECT_ROOT`（用户数据根 = exe 所在目录）不同：打包后 `web/` 是被
    `--add-data` 解压到 PyInstaller 临时目录里的，所以这里要看 `sys._MEIPASS`。
    实现已收敛到 `config.resource_root()`（ReShade addon 的定位也用它）。
    """
    from ..config import resource_root as _config_resource_root

    return _config_resource_root()


WEB_DIR = resource_root() / "web"


def index_html() -> Path:
    """窗口要加载的页面：有 Vite 产物就用它，否则回退原生页面。

    ⚠️ 判据**不能**用额外的"接管标记"文件：`vite build` 的 `emptyOutDir` 会把 `web/dist/`
    整个清掉重建，标记文件每次构建都会消失（2026-10-02 踩到：程序静默退回旧界面，
    而旧前端里恰好有个我漏声明的变量，于是日志里报 `modDownloadFinished is not defined`）。
    现在只看产物在不在：构建失败 → dist 不存在 → 自动回退旧页面，依然是安全的。
    """
    dist = WEB_DIR / "dist" / "index.html"
    return dist if dist.is_file() else WEB_DIR / "index.html"


def instance_root() -> Path:
    """本进程该用的**数据根**（防多开的锁就放它下面）。

    打包后 = `sys.executable` 所在目录（与全局口径一致：**数据根 = exe 旁边**）；
    源码运行时退回模块所在目录（保持开发/测试时的原行为）。
    Tauri 壳通过 `EMC_DATA_ROOT` 传入用户 exe 所在目录时优先采纳。
    """
    override = os.environ.get("EMC_DATA_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # ⚠️ 本文件比门面 `app.py` 深一层（`endfieldmodcontroller/shell/paths.py`）：
    #    门面原来数 `parent.parent` 到仓库根，这里要数**三级**才是同一个目录。
    return Path(__file__).resolve().parents[2]


#: 防多开的锁文件名；锁放在 `<数据根>/runtime/` 下。
LOCK_NAME = ".mc.lock"


def lock_path(root: Path | None = None) -> Path:
    """防多开的锁文件：`<数据根>/runtime/.mc.lock`。

    ⚠️ **数据根不能用无参 `AppConfig.load()`**（2026-10-03 踩到）：
    它读的是 `DEFAULT_CONFIG_PATH`（源码/插件所在位置），而用户实际运行的是**别处的 exe**
    （例如 modtest 下的那份 exe）。于是两个实例算出的锁位置不一致
    （一个写 modtest、一个写工作区），**互相看不见、谁都拦不住谁**，用户照样能开出两个、
    然后撞上 `WinError 5 拒绝访问 ... config.json.tmp-8668-4`。
    统一口径：**数据根 = exe 所在目录**（打包后取 `sys.executable`）。

    ⚠️ `root` 由调用方给（适配器传的是**门面** `app._instance_root()` 的结果）：
    `tests/misc/test_single_instance.py` 有 4 条用例按 `app._instance_root` 打桩换数据根，
    这里若自己数根目录，打桩就**静默失效** —— 锁会写回仓库根，测试看着"接管成功"其实没动
    被断言的那个文件（2026-12-12 拆包时踩到）。
    """
    base = instance_root() if root is None else Path(root)
    lock_dir = base / "runtime"
    lock_dir.mkdir(parents=True, exist_ok=True)
    return lock_dir / LOCK_NAME
