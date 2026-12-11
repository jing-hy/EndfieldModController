# SPDX-License-Identifier: AGPL-3.0-only
"""激活域**领域层**的判据（注入假端口，不碰真实磁盘）。

这三条都是"错了会真的伤到用户"的判据：库重叠时不许动任何文件、清理只许清我们自己的
产物、跳过复制必须两份指纹都对上。行为层（真的落盘）由 test_activation.py 等既有
用例覆盖，这里只钉判断本身。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller.usecases.activation import cleanup as uc_cleanup
from endfieldmodcontroller.usecases.activation import fingerprint as uc_fingerprint
from endfieldmodcontroller.usecases.activation import guard as uc_guard
from endfieldmodcontroller.usecases.activation import stage as uc_stage
from support.fakes_activation import fake_activation_ports

STAGING = Path("S:/Mods")
LIBRARY = Path("C:/lib")


def test_overlap_refuses_before_touching_anything(tmp_path: Path) -> None:
    """staging 与库重叠 ⇒ **一个文件都不动**就抛 LibraryGuardError（用户 2026-10-01 红线）。"""
    ports = fake_activation_ports(
        safety={"library_conflict": lambda lib, tgt: "目标就是 Mod 库本身"},
    )
    with pytest.raises(uc_guard.LibraryGuardError) as excinfo:
        uc_stage.stage_and_prepare(ports, LIBRARY, STAGING, tmp_path)
    assert "Mod 库" in str(excinfo.value)
    # 闸门在扫描/清理之前：**一次写/删/复制都不许发生**（只读的 resolve 不算）
    mutating = {
        ("files", "mkdirs"), ("files", "unlink"), ("files", "remove_tree"),
        ("files", "copy_tree"), ("files", "copy_file"), ("files", "write_text_atomic"),
        ("files", "write_json"), ("ini", "sanitize_copies"), ("ini", "lock_hotkeys"),
        ("probe", "write"), ("controller", "generate_controller_mod"), ("hotkeys", "patch"),
    }
    touched = sorted(set(ports.calls) & mutating)
    assert touched == [], f"重叠时还动了文件：{touched}"


def test_skip_needs_both_fingerprints_to_match() -> None:
    """「没变就跳过」必须**源指纹与产物指纹都对上**；拿不准（没有记录/算不出）一律不跳。"""
    assert uc_fingerprint.unchanged("12-900|12-900", "12-900", "12-900")
    # 只对上一边 ⇒ 不跳（只比源会漏掉"产物被外部改过"；只比产物会漏掉"源被改过"）
    assert not uc_fingerprint.unchanged("12-900|11-800", "12-900", "12-900")
    assert not uc_fingerprint.unchanged("11-800|12-900", "12-900", "12-900")
    # 没有记录（第一次跑）或算不出指纹 ⇒ 老老实实复制
    assert not uc_fingerprint.unchanged(None, "12-900", "12-900")
    assert not uc_fingerprint.unchanged("12-900|12-900", "", "12-900")
    assert not uc_fingerprint.unchanged("12-900|12-900", "12-900", "")


def test_cleanup_removes_only_our_own_artifacts() -> None:
    """清理只许动 MC_ 产物 + manifest 记过的路径；**库里的路径一律跳过**。"""
    manifest = STAGING / "EndfieldModControllerManaged" / "active_targets.json"
    in_library = LIBRARY / "陈" / "夏日"
    removed: list[str] = []
    ports = fake_activation_ports(
        files={
            "is_file": lambda path: Path(path) in {manifest, STAGING / "MC_Probe.ini"},
            # 清单里混着一条**指向库**的历史记录（配置变化留下的）
            "read_json": lambda path: [str(STAGING / "MC_陈_夏日"), str(in_library)],
            "exists": lambda path: Path(path) in {
                STAGING / "MC_Controller", STAGING / "MC_陈_夏日", in_library},
            "remove_tree": lambda path, ignore_errors=False: removed.append(str(path)),
            "unlink": lambda path: removed.append(str(path)),
        },
        safety={"is_library_safe": lambda lib, tgt: not str(tgt).startswith(str(LIBRARY))},
    )
    uc_cleanup.cleanup_staging(ports, STAGING, LIBRARY)

    assert str(in_library) not in removed, "库里的目录绝不能被清理清单带走"
    assert removed == [
        str(STAGING / "MC_陈_夏日"),
        str(STAGING / "MC_Controller"),
        str(STAGING / "MC_Probe.ini"),
    ]
