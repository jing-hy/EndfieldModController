# SPDX-License-Identifier: AGPL-3.0-only
"""解包：zip/tar 走标准库，7z/rar 走外部解压器（容忍「非零退出但已解出内容」）。

**只搬家，不改实现**（主控合并后会与 #42 的下载链路收敛成一份）。
"""
from __future__ import annotations

import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Callable

from ..messages import msg
from . import tools_7z as _tools


def extract_with_tool(archive: Path, target: Path, tool: tuple[str, str],
                      *, warn: Callable[[str], None] | None = None,
                      tolerate_partial: bool = False) -> None:
    """用外部解压器把 ``archive`` 解到 ``target``（调用方保证 target 是临时目录）。

    ``tolerate_partial``：解压器返回非零但**已经解出内容**时不当失败。

    为什么需要它（2026-10-01 实测）：Windows 自带的 bsdtar 解某些 RAR 时会为个别
    目录条目打印 `Archive entry has empty or unreadable filename ... skipping` 并以
    exit 1 收场 —— 文件其实已经解出来了。若照搬"非零即失败"，用户拖进来的 rar 会
    被判成"解压失败"，而内容明明在临时目录里。所以：有内容就继续（把原因写进日志），
    一个文件都没有才算真失败。依赖下载那条链路**不开**这个开关（半份资产比失败更糟）。
    """
    kind, exe = tool
    if kind == "7z":
        cmd = [exe, "x", "-y", f"-o{target}", str(archive)]
    else:
        # bsdtar：按扩展名/魔数自动识别格式；-C 指定输出目录
        cmd = [exe, "-xf", str(archive), "-C", str(target)]
    try:
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=600,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.CalledProcessError as exc:
        detail = ((exc.stderr or "") + (exc.stdout or "")).strip()[:300]
        message = f"{archive.name}: 解压失败（{kind} exit {exc.returncode}）：{detail}"
        # 只有"确实解出了东西"才容忍非零退出；空目录一律当真失败。
        if tolerate_partial and any(target.iterdir()):
            if warn is not None:
                warn(f"[WARN] {message}（已解出的内容仍会导入）")
            return
        raise RuntimeError(message) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(msg("archive.timeout", archive=archive.name)) from exc
    except OSError as exc:
        raise RuntimeError(msg("archive.tool_failed", archive=archive.name,
                               exe=exe, exc=exc)) from exc


def extract_archive(archive: Path, target: Path, *, strip_root: bool = True,
                    warn: Callable[[str], None] | None = None,
                    tolerate_partial: bool = False) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mc-extract-") as tmp:
        tmp_path = Path(tmp)
        suffixes = "".join(archive.suffixes).lower()
        if suffixes.endswith(".zip"):
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(tmp_path)
        elif suffixes.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar")):
            with tarfile.open(archive) as tf:
                tf.extractall(tmp_path)
        elif suffixes.endswith((".7z", ".rar")):
            tool = _tools.find_archive_tool()
            if not tool:
                raise RuntimeError(msg("archive.tool_missing", archive=archive.name))
            # 2026-10-01 修（⑩）：加超时与输出捕获 —— 原先没有 timeout，7z 卡住会让
            # 整个"更新依赖"永久挂起（界面假死），而且失败只有 "exit status 2"，
            # 拿不到任何原因（stderr 被丢掉了）。
            extract_with_tool(archive, tmp_path, tool, warn=warn, tolerate_partial=tolerate_partial)
        else:
            raise RuntimeError(f"unsupported archive format: {archive.name}")

        entries = list(tmp_path.iterdir())
        source = entries[0] if strip_root and len(entries) == 1 and entries[0].is_dir() else tmp_path
        for item in source.iterdir():
            dest = target / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
