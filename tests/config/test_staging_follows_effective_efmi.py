# SPDX-License-Identifier: AGPL-3.0-only
r"""中转 Mod 目录必须跟着"本次生效的那个 EFMI"走（2026-12-13 诊断包）。

现场（`capture-20261209-180815`）：用户把「使用内置 XXMI/EFMI」打开后，启动切到内置，
可中转目录还是外部 EFMI 的 `D:\EFMI\Mods` —— 控制器把 Mod 铺进外部、游戏读内置
（那份几乎是空的）⇒ **Mod 一个都不显示**；而手动用外部 XXMI 启动又一切正常。

这里钉的是**产品契约**（不是实现细节）：
  ① 开关、启动器、EFMI、中转目录**四者同源**，任何组合下都不允许"内置 + 外部"混用；
  ② 用户显式填过的旧值**直接覆盖**（产品口径：切换整体生效，不保留半套配置）；
  ③ 覆盖不了（撞 Mod 库 / 找不到生效 EFMI）必须**拦住启动**并给出可读原因，
     不许静默继续 —— 静默的后果是用户对着空 Mods 猜。
"""
from __future__ import annotations

import json
from pathlib import Path

from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.config import staging as uc_staging


def _make_builtin(root: Path) -> Path:
    """造内置 XXMI（带 EFMI 目录）并返回 EFMI 根。"""
    launcher = root / "runtime" / "builtin" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_bytes(b"exe")
    efmi = root / "runtime" / "builtin" / "XXMI" / "EFMI"
    (efmi / "Mods").mkdir(parents=True, exist_ok=True)
    (efmi / "d3d11.dll").write_bytes(b"dll")
    return efmi


def _make_external(root: Path, *, efmi_folder: Path) -> Path:
    """造外部 XXMI，配置里 importer_folder 指到 efmi_folder（可以是 XXMI 树之外）。"""
    launcher = root / "external" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_bytes(b"exe")
    config = root / "external" / "XXMI" / "XXMI Launcher Config.json"
    config.write_text(json.dumps({
        "Launcher": {"active_importer": "EFMI"},
        "Importers": {"EFMI": {"Importer": {
            "importer_folder": str(efmi_folder).replace("\\", "/"),
            "game_folder": "",
            "extra_libraries": "",
        }}},
    }, ensure_ascii=False), encoding="utf-8")
    (efmi_folder / "Mods").mkdir(parents=True, exist_ok=True)
    (efmi_folder / "d3dx.ini").write_text("[Loader]", encoding="utf-8")
    (efmi_folder / "d3d11.dll").write_bytes(b"dll")
    return launcher


def _config(root: Path, **overrides) -> AppConfig:
    data = dict(
        library_dir=str(root / "library"),
        runtime_dir=str(root / "runtime"),
        builtin_runtime_dir=str(root / "runtime" / "builtin"),
    )
    data.update(overrides)
    cfg = AppConfig(**data)
    # 与真实加载一致：数据根 = config.json 所在目录（`base_dir` 读 `_config_path`）。
    # 不设的话 `runtime/...` 这类相对值会按**本仓库**解析，断言就指到真实目录上了。
    cfg._config_path = str(Path(root).resolve() / "config.json")
    return cfg


# ─────────────── ① 开内置 ⇒ 中转必须回到内置（覆盖旧的外部值） ───────────────


def test_switch_to_builtin_overwrites_external_staging(tmp_path):
    """★ 现场复现：开了「使用内置」但中转还钉在外部 EFMI 的 Mods ⇒ 自动改回内置。"""
    builtin_efmi = _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    cfg = _config(tmp_path, use_builtin_runtime=True, xxmi_launcher=str(launcher),
                  staging_mods_dir=str(external_efmi / "Mods"))

    result = uc_staging.align_staging(cfg._ports() if hasattr(cfg, "_ports") else _ports(), cfg)

    assert result["changed"] is True, result
    assert result["blocked"] is False
    assert Path(cfg.resolve_path(cfg.staging_mods_dir)) == builtin_efmi / "Mods"
    assert "不是同一个目录" in result["message"]


def _ports():
    """配置域端口（与 AppConfig 内部用的是同一组实现）。"""
    from endfieldmodcontroller.config import _ports as build

    return build()


def test_external_staging_is_left_alone_when_match(tmp_path):
    """已经一致（内置 vs 内置）时**一次都不写**：幂等。"""
    _make_builtin(tmp_path)
    cfg = _config(tmp_path, use_builtin_runtime=True,
                  staging_mods_dir="runtime/builtin/XXMI/EFMI/Mods")
    result = uc_staging.align_staging(_ports(), cfg)
    assert result["changed"] is False
    assert result["message"] == ""


# ─────────────── ② 用外部（含 EFMI 单独装树外）⇒ 中转跟到那份 ───────────────


def test_external_split_install_follows_importer_folder(tmp_path):
    r"""`XXMI` 与 `EFMI` 分装（`importer_folder` 指树外）也是生效判据。

    老判据只认 `<XXMI>\EFMI\d3d11.dll` —— 这里那份在树外，于是被当成"没有外部 EFMI"，
    中转留成内置默认 ⇒ 又变成"铺内置、读外部"。
    """
    _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    cfg = _config(tmp_path, use_builtin_runtime=False, xxmi_launcher=str(launcher),
                  staging_mods_dir="runtime/builtin/XXMI/EFMI/Mods")

    result = uc_staging.align_staging(_ports(), cfg)

    assert result["changed"] is True
    assert Path(cfg.resolve_path(cfg.staging_mods_dir)) == external_efmi / "Mods"


def test_builtin_switch_ignores_stale_importer_folder(tmp_path):
    """开了内置 ⇒ **绝不再看** XXMI 配置里的 importer_folder（那是外部旧值）。"""
    builtin_efmi = _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    cfg = _config(tmp_path, use_builtin_runtime=True, xxmi_launcher=str(launcher))

    assert uc_staging.effective_efmi_dir(_ports(), cfg) == builtin_efmi


# ─────────────── ③ 拦得住：启动前校验 ───────────────


def test_validate_blocks_when_staging_is_not_the_effective_efmi(tmp_path):
    """自动对齐被拒（撞库）时**必须拦住启动**，并说清两边分别是哪个目录。"""
    from endfieldmodcontroller.usecases.config import validate as uc_validate

    builtin_efmi = _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    # 库 = 内置 EFMI 的 Mods ⇒ 对齐会撞库，只能拦
    cfg = _config(tmp_path, use_builtin_runtime=True, xxmi_launcher=str(launcher),
                  library_dir=str(builtin_efmi / "Mods"),
                  staging_mods_dir=str(external_efmi / "Mods"))

    aligned = uc_staging.align_staging(_ports(), cfg)
    assert aligned["blocked"] is True
    assert "互相包含" in aligned["message"]

    problems = uc_validate.validate(_ports(), cfg)
    assert any("不是同一个目录" in item for item in problems), problems


def test_validate_passes_after_alignment(tmp_path):
    """对齐之后校验就干净了（否则每次启动都会被自己拦）。"""
    from endfieldmodcontroller.usecases.config import validate as uc_validate

    _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    cfg = _config(tmp_path, use_builtin_runtime=True, xxmi_launcher=str(launcher),
                  staging_mods_dir=str(external_efmi / "Mods"))

    uc_staging.align_staging(_ports(), cfg)
    problems = uc_validate.validate(_ports(), cfg)
    assert not [item for item in problems if "不是同一个目录" in item], problems


# ─────────────── ④ 界面拿到的必须是派生值 ───────────────


def test_auto_staging_never_shows_the_stale_field(tmp_path):
    """设置页/打开目录读的是派生值：与"游戏真正读的 Mods"一致。"""
    builtin_efmi = _make_builtin(tmp_path)
    external_efmi = tmp_path / "D-EFMI"
    launcher = _make_external(tmp_path, efmi_folder=external_efmi)
    cfg = _config(tmp_path, use_builtin_runtime=True, xxmi_launcher=str(launcher),
                  staging_mods_dir=str(external_efmi / "Mods"))

    assert Path(cfg.staging_auto_value) == builtin_efmi / "Mods"
