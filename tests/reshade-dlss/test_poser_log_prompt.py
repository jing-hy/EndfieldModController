# SPDX-License-Identifier: AGPL-3.0-only
"""「还没有 Poser 日志」是**提示**、不是错误（2026-11-29 用户截图）。

现场：设置页连点几次「打开 Poser 日志」，屏幕上叠满十几条红色
「还没有 Poser 日志（进过一次游戏才会有）」—— 因为 `run()` 对 `ok: false`
一律弹 danger toast。用户的要求是：

    「日志包收集不能强制要求所有都有日志，有可能有些功能没用过，
      只提示，但还是要生成日志包，并在日志包中记录」

本文件钉住两件事：
① 日志不存在（功能没用过）⇒ `ok=True` + `missing=True`，前端走普通提示；
② 诊断包的采集清单里**一定有一条** `plugin/poser_log.txt`（缺也是 missing 一行），
   不是"没用过就整条消失"。
"""
from __future__ import annotations

from pathlib import Path

from endfieldmodcontroller import api as A
from endfieldmodcontroller import diagnostics, poser
from endfieldmodcontroller.config import AppConfig


def _api(tmp_path: Path) -> A.EndfieldModControllerApi:
    (tmp_path / "runtime").mkdir(parents=True, exist_ok=True)
    (tmp_path / "library").mkdir(parents=True, exist_ok=True)
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text("{}", encoding="utf-8")
    cfg = AppConfig.load(cfg_path)
    cfg.data_root = str(tmp_path)
    cfg.library_dir = "library"
    cfg.save()
    return A.EndfieldModControllerApi(str(cfg_path))


def test_missing_poser_log_is_a_hint_not_an_error(tmp_path, monkeypatch):
    api = _api(tmp_path)
    game = tmp_path / "game"
    (game / "plugin").mkdir(parents=True)
    monkeypatch.setattr(poser, "game_dir", lambda config: game)

    result = api.poser_log_tail()
    assert result["ok"] is True, "功能没用过不该算错误（否则设置页每次点都弹一条红色 toast）"
    assert result["missing"] is True
    assert result["lines"] == []
    assert "进过一次游戏" in result["message"]

    (game / "plugin" / poser.LOG_NAME).write_text("hello\nworld\n", encoding="utf-8")
    result = api.poser_log_tail()
    assert result["ok"] is True
    assert not result.get("missing")
    assert result["lines"] == ["hello", "world"]


def test_bundle_manifest_records_the_missing_poser_log(tmp_path, monkeypatch):
    """缺的条目也要在采集清单里留一行 —— 否则包交上来还得再问一轮。"""
    import zipfile

    config = AppConfig()
    root = tmp_path / "runtime"
    for sub in ("dlss5", "reshade", "logs", "builtin"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(AppConfig, "runtime_path", property(lambda self: root))
    monkeypatch.setattr(AppConfig, "dlss5_path", property(lambda self: root / "dlss5"))
    monkeypatch.setattr(AppConfig, "reshade_runtime_path", property(lambda self: root / "reshade"))
    monkeypatch.setattr(AppConfig, "staging_mods_path",
                        property(lambda self: root / "builtin" / "XXMI" / "EFMI" / "Mods"))
    game = tmp_path / "game"
    (game / "plugin").mkdir(parents=True)

    bundle = diagnostics.create_diagnostic_bundle(config, game_dir=game, note="test")
    with zipfile.ZipFile(bundle) as archive:
        manifest = archive.read("capture-manifest.txt").decode("utf-8", "replace")
    assert "plugin/poser_log.txt" in manifest, "没用过 Poser 时，采集清单里也要有这一条"
    assert "[missing] plugin/poser_log.txt" in manifest
