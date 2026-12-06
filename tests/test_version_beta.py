# SPDX-License-Identifier: AGPL-3.0-only
"""测试构建的版本号：`<最新 Release + 1>-beta.<N>`（2026-12-05 用户要求）。

用户原话：「改一下测试过程中的版本号逻辑，应该用比最新多一，然后 beta.几这样的，
具体 beta 几由构建脚本自动计数，beta 要全线兼容也能正确自更新，beta 大于上一版本，
本版本无 beta 大于正式」。

所以三段语义都要钉住：
  ① `1.7.4-beta.2 > 1.7.4-beta.1 > 1.7.3`（beta 大于上一版本、序号递增）；
  ② `1.7.4 > 1.7.4-beta.9`（本版本正式 > 任何 beta ⇒ 正式一发出来就提示更新）；
  ③ 计数由构建脚本负责：同一 base 序号 +1，换了 base 从 1 重新数。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_release as BR  # noqa: E402
import release_version as RV  # noqa: E402
from endfieldmodcontroller import version as V  # noqa: E402


class TestParseVersion:
    def test_beta_index_is_part_of_the_key(self) -> None:
        assert V.parse_version("1.7.4-beta.1") == (1, 7, 4, 0, 1)
        assert V.parse_version("1.7.4-beta.3") == (1, 7, 4, 0, 3)
        assert V.parse_version("1.7.4") == (1, 7, 4, 1, 0)

    def test_beta_numbered_above_previous_release(self) -> None:
        assert V.is_newer("1.7.4-beta.1", "1.7.3")
        assert not V.is_newer("1.7.3", "1.7.4-beta.1")

    def test_beta_indexes_are_ordered(self) -> None:
        assert V.is_newer("1.7.4-beta.2", "1.7.4-beta.1")
        assert V.is_newer("1.7.4-beta.10", "1.7.4-beta.9")
        assert not V.is_newer("1.7.4-beta.1", "1.7.4-beta.2")

    def test_release_beats_any_beta_of_same_version(self) -> None:
        # 装上 beta.9 的用户，1.7.4 正式发布后必须提示可更新
        assert V.is_newer("1.7.4", "1.7.4-beta.9")
        assert not V.is_newer("1.7.4-beta.9", "1.7.4")

    def test_beta_without_number_is_zero(self) -> None:
        assert V.parse_version("1.0.10-beta") == (1, 0, 10, 0, 0)
        assert V.is_newer("1.0.10-beta.1", "1.0.10-beta")

    def test_strip_and_same_release_unchanged(self) -> None:
        assert V.strip_prerelease("1.7.4-beta.3") == "1.7.4"
        assert V.same_release("1.7.4-beta.3", "1.7.4")
        assert not V.same_release("1.7.4-beta.3", "1.7.5")

    def test_unknown_version_still_returns_single_zero(self) -> None:
        # alerts.version_applies 靠"取不出数字"判未知版本 ⇒ 不挡；这条老口径不能破
        assert V.parse_version("") == (0,)
        assert V.parse_version("beta") == (0,)


class TestTestVersion:
    def test_first_beta(self) -> None:
        assert RV.test_version("1.7.3", "1.7.3") == "1.7.4-beta.1"

    def test_counts_up_within_same_base(self) -> None:
        assert RV.test_version("1.7.3", "1.7.4-beta.1") == "1.7.4-beta.2"
        assert RV.test_version("1.7.3", "1.7.4-beta.9") == "1.7.4-beta.10"

    def test_new_release_restarts_counting(self) -> None:
        assert RV.test_version("1.7.4", "1.7.4-beta.9") == "1.7.5-beta.1"

    def test_offline_keeps_counting(self) -> None:
        # 查不到 Release（离线 / 本地没 tag）时也要能出测试版，且序号继续递增
        assert RV.test_version("", "1.7.4-beta.9") == "1.7.4-beta.10"
        assert RV.test_version("", "1.7.3") == "1.7.4-beta.1"

    def test_garbage_returns_empty(self) -> None:
        assert RV.test_version("", "abc") == ""

    def test_local_base_ahead_is_not_pulled_back(self) -> None:
        """★ 本地 base 已领先最新 Release 一个号以上时**保留本地 base**（2026-12-06 修）。

        现场：v2 重构要给 2.0.0 的测试包，而线上最新 Release 还是 1.7.5。
        修之前 `test_version("1.7.5", "2.0.0-beta.1")` 会算出 **1.7.6-beta.1** ——
        版本被"降级"，用户要的 2.0.0 直接丢掉（大版本跃迁被 latest+1 拉回）。
        """
        assert RV.test_version("1.7.5", "2.0.0-beta.1") == "2.0.0-beta.2"
        assert RV.test_version("1.7.5", "2.0.0") == "2.0.0-beta.1"

    def test_normal_ahead_one_still_follows_latest(self) -> None:
        """只领先一个号（正常发版节奏）时仍按 latest+1 算，不因为上面那条而改变口径。"""
        assert RV.test_version("1.7.5", "1.7.6-beta.2") == "1.7.6-beta.3"


class TestReleaseRuleCheck:
    """推送/构建时的「本地版本 vs 最新 Release」核对口径。"""

    def test_major_bump_is_allowed(self, monkeypatch) -> None:
        """本地 2.0.0-beta.N 对比线上 1.7.5：大版本跃迁，规则通过（不再报 WARN）。"""
        monkeypatch.setattr(RV, "latest_release_version", lambda: "1.7.5")
        result = RV.check("2.0.0-beta.2")
        assert result["ok"] is True
        assert result["kind"] == "ahead-major"

    def test_off_version_is_still_flagged(self, monkeypatch) -> None:
        """但不是所有"高出"都放行：1.9.0 相对 1.7.5 既非 +1 也没到 2.0.0，仍要报。"""
        monkeypatch.setattr(RV, "latest_release_version", lambda: "1.7.5")
        assert RV.check("1.9.0")["ok"] is False


class TestReleaseReady:
    def test_beta_is_rejected_for_release_build(self) -> None:
        assert RV.release_ready_version("1.7.4-beta.2") == ""

    def test_plain_version_is_accepted(self) -> None:
        assert RV.release_ready_version("1.7.4") == "1.7.4"


class TestBuildWritesVersion:
    def test_apply_test_version_writes_and_counts(self, tmp_path: Path, monkeypatch) -> None:
        version_py = tmp_path / "version.py"
        version_py.write_text('__version__ = "1.7.3"\n', encoding="utf-8")
        monkeypatch.setattr(BR, "VERSION_PY", version_py)
        monkeypatch.setattr(BR, "latest_release_version", lambda: "1.7.3")

        assert BR.apply_test_version("1.7.3") == "1.7.4-beta.1"
        assert '__version__ = "1.7.4-beta.1"' in version_py.read_text(encoding="utf-8")
        # 第二次构建：从文件里读回来再 +1（计数真实落盘，不是只在内存里）
        assert BR.apply_test_version(BR.read_version()) == "1.7.4-beta.2"

    def test_release_flag_refuses_beta(self) -> None:
        with pytest.raises(SystemExit):
            BR.require_release_version("1.7.4-beta.1")
        assert BR.require_release_version("1.7.4") == "1.7.4"
