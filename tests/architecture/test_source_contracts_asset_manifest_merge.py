# SPDX-License-Identifier: AGPL-3.0-only
"""asset manifest merge.py 的源码结构契约

从 tests/components/test_asset_manifest_merge.py 拆出来的：断言的是**源码/清单的结构契约**（"某个调用点必须存在""不许出现某写法"），
不是可观察的行为 —— 按测试分层规范只能住在 architecture/。同一批的行为断言仍留在原组。
"""
from __future__ import annotations
from __future__ import annotations
import json
import pathlib
import pytest
from endfieldmodcontroller import runtime_assets as ra

OLD_ENTRY = {"renodx-dlss5-4.7_汉化.addon64": {"size": 1732608, "parts": ["a.xz"]}}

NEW_ENTRY = {
    "renodx-dlss5.addon64": {"size": 1921024, "parts": ["b.xz"]},
}


def test_dlss5_pack_ships_with_the_assets_bundle():
    """★ DLSS5 组件包改随 assets-bundle.zip 分发（2026-11-28 体积裁剪）。

    原来它被塞进 exe，图的是"换 exe 也能拿到新清单"；现在整组走资产包，
    于是"升级用户拿得到"要靠下面两环，缺一环就回到"永远补不上"的老问题：
      ① 资产包脚本**整目录**打包（含 assets/dlss5/*.xz，不是白名单挑）；
      ② 缺组时 ensure_all 会 fetch_bundle（否则清单在、文件却永远没有）。
    """
    root = pathlib.Path(ra.__file__).resolve().parents[1]
    bundle_src = (root / "scripts" / "build_assets_bundle.py").read_text(encoding="utf-8")
    assert "ASSETS.rglob" in bundle_src, "资产包必须整目录打包，否则 dlss5 的 .xz 进不去"

    # 编排已搬到用例层（门面只剩转发）：判据读的是**真正写那两处**的文件。
    from endfieldmodcontroller.usecases.assets import expand as uc_expand
    from endfieldmodcontroller.usecases.assets import bundle as uc_bundle

    source = pathlib.Path(uc_expand.__file__).read_text(encoding="utf-8")
    assert "missing_asset_groups(" in source, "缺组判据不能丢"
    assert "fetch_bundle(" in source, "缺组时要真的去拉资产包"
    assert "fetch_bundle(" in pathlib.Path(uc_bundle.__file__).read_text(encoding="utf-8")
