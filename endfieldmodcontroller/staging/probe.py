# SPDX-License-Identifier: AGPL-3.0-only
"""加载探针：往 staging 根铺一份 `MC_Probe.ini`，用来确认"我们生成的 ini 有没有被加载"。"""
from __future__ import annotations

from pathlib import Path

from . import files as _files

PROBE_NAME = "MC_Probe.ini"

# 加载探针：只用来确认「我们生成的 ini 有没有被加载、`[Present]` 有没有跑」。
# 2026-10-02（用户批准「探针可以清掉」）：**不再每帧自增** —— 改成每 5 秒记一次，
# 「计数在涨」这个判据不变，而每帧的开销归零。`$mc_probe_loaded` 是常量，零开销。
PROBE_TEXT = (
    "; EndfieldModController load probe" + chr(10)
    + "[Constants]" + chr(10)
    + "global persist $mc_probe_loaded = 20261001" + chr(10)
    + "global persist $mc_probe_frames = 0" + chr(10)
    + "global persist $mc_probe_t = 0" + chr(10)
    + "[Present]" + chr(10)
    + "if time > $mc_probe_t" + chr(10)
    + "    $mc_probe_t = time + 5" + chr(10)
    + "    $mc_probe_frames = $mc_probe_frames + 1" + chr(10)
    + "endif" + chr(10)
)


def write(staging_root: Path) -> None:
    """把探针写到 staging 根（覆盖旧的）。"""
    _files.write_text_atomic(Path(staging_root) / PROBE_NAME, PROBE_TEXT, newline=chr(10))
