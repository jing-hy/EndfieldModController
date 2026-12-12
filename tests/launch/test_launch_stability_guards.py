# SPDX-License-Identifier: AGPL-3.0-only
r"""钉住 2026-11-28 那次「走启动器就崩、独立启动 EFMI 能进」的三处编排层修复。

诊断包 `diagnostics-20261128-220053`（用户 `D:\EndfieldModController`，完整版）：

```
22:00:19 备份原版 d3dcompiler_47.dll -> d3dcompiler_47.dll.bak
22:00:19 安装注入 d3dcompiler_47.dll          ← 乳摇 loader proxy 顶替系统模块
22:00:19 安装注入 vulkan-1.dll
22:00:19 WARN 未找到乳摇工具目录               ← 工具都没有，却照样铺
22:00:19 WARN …这种状态游戏会在启动约 30 秒后退出
```

三处修复：① 工具目录缺失 ⇒ 一条注入都不铺；② 合法的外部 EFMI 布局（`D:\XXMI` +
`D:\EFMI`）不再被判成"指错了"；③ 系统模块真被顶替时**拒绝启动**。
"""
from __future__ import annotations

from pathlib import Path

from endfieldmodcontroller import launcher, secondary_motion
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller import reshade_integration


def _config(tmp_path: Path, game: Path, **extra) -> AppConfig:
    (game / "Endfield.exe").write_bytes(b"")
    kwargs = dict(
        library_dir=str(tmp_path / "library"),
        runtime_dir=str(tmp_path / "runtime"),
        staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"),
        game_exe=str(game / "Endfield.exe"),
        dependency_manifest=str(Path(__file__).resolve().parents[2] / "dependencies.json"),
    )
    kwargs.update(extra)
    return AppConfig(**kwargs)


def test_sbm_deploys_from_bundled_assets_without_tool_dir(tmp_path: Path, monkeypatch) -> None:
    r"""乳摇工具目录不存在 ⇒ **照样用随包 assets 铺**，但一个 loader proxy 都不碰。

    2026-12-12 卡 #37 语义变更（原用例 `test_sbm_skips_injection_when_tool_dir_missing`）：
    乳摇改为**控制器直接注入**，注入的前提是 `plugin\sbm.dll` 与插件数据在位；而这两样的来源
    一直是「随包 assets 优先、乳摇工具目录其次」——工具目录（那只是管理器本体）缺失时**不该连
    注入都做不了**。于是：

      * 仍然**绝不拆**用户/Poser 铺着的 loader proxy（两个组件共用同一个 loader，拆了会把对方废掉）；
      * **不再铺** vulkan-1 / d3dcompiler_47 这两个 proxy（直接注入不需要它们）；
      * 插件本体与插件数据改成**一定要在位**（否则直接注入没有东西可注）。

    要拆游戏目录里那套 loader，仍然只有用户点「清理游戏目录注入」才算数。
    """
    game = tmp_path / "game"
    game.mkdir()
    # 造一个"以前铺过"的 proxy（小文件 + 标记串）
    proxy_bytes = b"[LOADER] started " + b"x" * 1024
    (game / "d3dcompiler_47.dll").write_bytes(proxy_bytes)
    # 随包 assets 用临时目录造（不读仓库里那份真实载荷，也不写真实 runtime）
    assets = tmp_path / "assets" / "secondary_motion"
    (assets / "plugin").mkdir(parents=True)
    (assets / "plugin" / "sbm.dll").write_bytes(b"fake-sbm")
    (assets / "data").mkdir(parents=True)
    (assets / "data" / "characters.default.json").write_text(
        '{"characters": {}}', encoding="utf-8")
    (assets / "presets").mkdir(parents=True)
    (assets / "presets" / "Default.json").write_text('{"characters": {}}', encoding="utf-8")
    monkeypatch.setattr(secondary_motion, "_assets_root", lambda cfg=None: tmp_path / "assets")
    cfg = _config(tmp_path, game,
                  secondary_motion_dir=str(tmp_path / "no-such-tool"),
                  secondary_motion_injection=True)
    result = secondary_motion.ensure_injection(cfg)
    assert result.get("ok") is True, result
    # 工具目录缺失不再是"这一轮跳过"：随包 assets 就是源
    assert result.get("skipped") is None, result
    # 原有那份 proxy 原样不动（不拆、不还原、不覆盖）
    assert (game / "d3dcompiler_47.dll").read_bytes() == proxy_bytes
    # 不再铺 loader proxy（直接注入不需要它们）
    assert not (game / "vulkan-1.dll").is_file()
    # 但插件本体与插件数据必须铺到位（否则注入没有东西可注）
    assert (game / "plugin" / "sbm.dll").read_bytes() == b"fake-sbm"
    assert (game / "SecondaryMotion" / "data" / "characters.default.json").is_file()
    assert (game / "SecondaryMotion" / "presets" / "Default.json").is_file()


def test_external_efmi_install_is_sane(tmp_path: Path) -> None:
    r"""`importer_folder` 指向 XXMI 之外的独立 EFMI 安装是**合法布局**。

    现场：`D:\XXMI` + `D:\EFMI`（EFMI 根带 Core/EFMI 与 d3d11.dll）。原来这条判据
    要求"必须在 XXMI 树内"⇒ 每轮启动都去改用户的 importer_folder。
    """
    xxmi_root = tmp_path / "XXMI"
    xxmi_root.mkdir()
    external = tmp_path / "EFMI"
    (external / "Core" / "EFMI").mkdir(parents=True)
    (external / "d3d11.dll").write_bytes(b"loader")
    assert launcher._efmi_folder_is_sane(external, xxmi_root) is True


def test_mod_library_lookalike_is_still_rejected(tmp_path: Path) -> None:
    """但"被误指到 Mod 库"那种散落 dll 仍要判不合规（原来那条保护不能丢）。"""
    xxmi_root = tmp_path / "XXMI"
    xxmi_root.mkdir()
    library = tmp_path / "library"
    (library / "some_mod").mkdir(parents=True)
    (library / "d3d11.dll").write_bytes(b"mod dll")
    assert launcher._efmi_folder_is_sane(library, xxmi_root) is False

