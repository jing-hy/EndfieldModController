# SPDX-License-Identifier: AGPL-3.0-only
"""启动命令与环境：XXMI 的启动参数、ReShade 的环境变量覆盖。

ReShade 必须留在**游戏目录之外**（硬边界：不动第三方本体 / 不往游戏目录写）——
所以这里给出 `RESHADE_BASE_PATH_OVERRIDE`，指向运行目录下的 `reshade`。
进程环境由端口提供（领域不自己 `import os`），本模块只决定"覆盖哪几个变量、值是什么"。
"""
from __future__ import annotations

from pathlib import Path

from .ports import Ports

# ---------------------------------------------------------------------------
# Launch helpers
# ---------------------------------------------------------------------------
def build_xxmi_launch_command(
    xxmi_launcher: Path,
    game_exe: Path | None = None,
    *,
    update: bool = False,
    nogui: bool = True,
) -> list[str]:
    """Build an XXMI Launcher command that starts EFMI.

    ``nogui=True`` starts the game in the background without the XXMI window.
    ``nogui=False`` shows the normal XXMI Launcher window and lets XXMI start
    the game from there, which is the behaviour most users expect from XXMI.
    """
    cmd = [str(xxmi_launcher)]
    if update:
        cmd.append("--update")
    if nogui:
        cmd.append("--nogui")
    cmd += ["--xxmi", "EFMI"]
    if game_exe is not None:
        cmd.append(str(game_exe))
    return cmd


def build_reshade_launch_env(ports: Ports, runtime_dir: Path) -> dict[str, str]:
    """Return environment overrides that keep ReShade outside the game dir."""
    env = ports.files.environ_copy()
    reshade_dir = (runtime_dir / "reshade").resolve()
    env["RESHADE_BASE_PATH_OVERRIDE"] = str(reshade_dir)
    env["RESHADE_DISABLE_LOADING_CHECK"] = "1"
    return env

