# SPDX-License-Identifier: AGPL-3.0-only
"""构建脚本默认**两版都做**（2026-12-05 用户要求）。

用户原话：「你 beta 版本打包为什么不打 lite，上次没打，你看看 release 里的 lite 是不是真的」。
查证：`v1.7.4-beta.3` 的 Lite 是 v1.7.3 的旧产物（缺省只构建完整版、Lite 沿用 dist 旧文件）。
现在缺省即 `["full", "lite"]`；`--edition X` 仍可只打一版（快速验证用）。
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "build_release.py"


@pytest.fixture()
def module():
    spec = importlib.util.spec_from_file_location("build_release", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)          # type: ignore[union-attr]
    return loaded


def test_default_builds_both_editions(module):
    assert module.parse_editions([]) == ["full", "lite"]


def test_single_edition_still_supported(module):
    assert module.parse_editions(["--edition", "full"]) == ["full"]
    assert module.parse_editions(["--edition=lite"]) == ["lite"]


def test_all_editions_flag(module):
    assert module.parse_editions(["--all-editions"]) == ["full", "lite"]


def test_unknown_edition_rejected(module):
    with pytest.raises(SystemExit):
        module.parse_editions(["--edition", "nope"])
