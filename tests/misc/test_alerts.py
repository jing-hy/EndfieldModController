# SPDX-License-Identifier: AGPL-3.0-only
"""公告 / 异常状态预警（alerts.json）的离线测试。

覆盖：contents 响应解码、条目规范化、过期判定、强制停留秒数的优先级、
「公告只弹一次」与「critical 每次都弹」这两条相反的行为，以及「还原配置」的可逆性。
全程不发网络请求（overview 支持直接喂文档）。
"""
from __future__ import annotations
import pytest

import base64
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import alerts
from endfieldmodcontroller.config import AppConfig


def _doc(items, **extra):
    return {"schema": 1, "alerts": items, **extra}


class _Env_AlertsTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-alerts-")
        self.root = Path(self.tmp.name)
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            builtin_runtime_dir=str(self.root / "runtime" / "builtin"),
        )
        self.config._config_path = str(self.root / "config.json")

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_alerts():
    env = _Env_AlertsTests()
    yield env
    env._teardown()


def test_decode_contents_base64(env_alerts) -> None:
    payload = {"content": base64.b64encode(json.dumps(_doc([])).encode()).decode(), "encoding": "base64"}
    assert (alerts.decode_contents(payload) == _doc([]))


def test_decode_contents_accepts_plain_document(env_alerts) -> None:
    assert (alerts.decode_contents(_doc([{"id": "a"}])) == _doc([{"id": "a"}]))


def test_decode_contents_rejects_garbage(env_alerts) -> None:
    for bad in ({"foo": 1}, [], "x"):
        with pytest.raises(ValueError):
            alerts.decode_contents(bad)


def test_normalize_skips_items_without_id(env_alerts) -> None:
    items = alerts.normalize(_doc([{"title": "无 id"}, {"id": "ok", "title": "有 id"}]))
    assert ([i["id"] for i in items] == ["ok"])


def test_normalize_level_and_hold(env_alerts) -> None:
    items = alerts.normalize(_doc([
        {"id": "a", "level": "CRITICAL"},
        {"id": "b", "level": "乱写"},
        {"id": "c", "hold_seconds": 999},
        {"id": "d", "hold_seconds": -5},
    ]))
    assert (items[0]["level"] == "critical")
    assert (items[1]["level"] == "info")            # 非法级别兜底成 info
    assert (items[2]["hold_seconds"] == alerts.MAX_HOLD_SECONDS)
    assert (items[3]["hold_seconds"] == 0)


def test_is_expired(env_alerts) -> None:
    now = datetime(2026, 9, 30, 12, 0, 0)
    assert (not alerts.is_expired("", now))
    assert (not alerts.is_expired("2026-09-30", now))     # 当天仍有效
    assert (alerts.is_expired("2026-09-29", now))
    assert (alerts.is_expired("2026-09-30T11:00:00", now))
    assert (not alerts.is_expired("2026-09-30T13:00:00", now))
    assert (not alerts.is_expired("看不懂的日期", now))    # 解析不了就当不过期


def test_hold_seconds_precedence(env_alerts) -> None:
    doc = _doc([], default_hold_seconds=20)
    assert (alerts.hold_seconds(doc, None) == 20)                     # 文档默认
    assert (alerts.hold_seconds(doc, {"hold_seconds": 5}) == 5)       # 条目优先
    assert (alerts.hold_seconds(_doc([]), None) == alerts.DEFAULT_HOLD_SECONDS)


def test_announcements_pop_once_critical_always(env_alerts) -> None:
    doc = _doc(
        [{"id": "news", "level": "info", "title": "公告"},
         {"id": "ban", "level": "critical", "title": "封号预警"}],
        default_hold_seconds=7,
    )
    first = alerts.overview(env_alerts.config, document=doc)
    assert ([a["id"] for a in first["announcements"]] == ["news"])
    assert ([a["id"] for a in first["critical"]] == ["ban"])
    assert (first["critical"][0]["hold_seconds"] == 7)

    alerts.mark_seen(env_alerts.config, ["news"])
    second = alerts.overview(env_alerts.config, document=doc)
    assert (second["announcements"] == [])                          # 公告不再弹
    assert ([a["id"] for a in second["critical"]] == ["ban"])       # 预警照样弹


def test_expired_alert_not_returned(env_alerts) -> None:
    doc = _doc([{"id": "old", "level": "critical", "until": "2000-01-01"}])
    assert (alerts.overview(env_alerts.config, document=doc)["critical"] == [])


def test_mark_seen_dedupes_and_caps(env_alerts) -> None:
    alerts.mark_seen(env_alerts.config, ["a", "a", "b"])
    alerts.mark_seen(env_alerts.config, ["b", "c"])
    ids = alerts._read_json(alerts.seen_path(env_alerts.config))["ids"]
    assert (ids == ["a", "b", "c"])


def test_load_document_falls_back_to_cache(env_alerts) -> None:
    alerts._write_json(alerts.cache_path(env_alerts.config), _doc([{"id": "cached"}]))
    with mock.patch.object(alerts, "fetch_document", side_effect=RuntimeError("断网")):
        doc = alerts.load_document(env_alerts.config)
    assert ([i["id"] for i in alerts.normalize(doc)] == ["cached"])


def test_overview_without_any_data(env_alerts) -> None:
    with mock.patch.object(alerts, "fetch_document", side_effect=RuntimeError("断网")):
        overview = alerts.overview(env_alerts.config)
    assert (not overview["ok"])
    assert (overview["announcements"] == [])
    assert (overview["critical"] == [])


def test_safe_mode_closes_injections_and_is_undoable(env_alerts) -> None:
    # ⚠️ 用 `INJECTION_FIELDS` **自己遍历**来置位，不要手写那几个键
    # （2026-10-13 接入 EndfieldJiggle 时踩到）：原来这里写死四个开关，白名单加了第五个
    # 之后，下面"undo 要把它们恢复成原状"的断言必然失败 —— 因为新键从来没被打开过。
    # 遍历白名单本身，以后再加组件就自动覆盖，不必回来改这个测试。
    for name in alerts.INJECTION_FIELDS:
        setattr(env_alerts.config, name, not bool(alerts._SAFE_MODE_TARGETS.get(name, False)))
    with mock.patch("endfieldmodcontroller.launcher.ensure_injections", return_value={"ok": True}), \
            mock.patch("endfieldmodcontroller.game_clean.backup_and_clean",
                       return_value={"ok": True, "moved": ["d3d12.dll"], "backup_dir": "x"}):
        result = alerts.safe_mode(env_alerts.config)
    assert (result["ok"])
    for name in alerts.INJECTION_FIELDS:
        expected = bool(alerts._SAFE_MODE_TARGETS.get(name, False))
        assert bool(getattr(env_alerts.config, name)) is expected, name
    assert (alerts.restore_point_path(env_alerts.config).is_file())

    with mock.patch("endfieldmodcontroller.launcher.ensure_injections", return_value={"ok": True}):
        undo = alerts.undo_safe_mode(env_alerts.config)
    assert (undo["ok"])
    for name in alerts.INJECTION_FIELDS:
        expected_before = not bool(alerts._SAFE_MODE_TARGETS.get(name, False))
        assert bool(getattr(env_alerts.config, name)) is expected_before, name


def test_undo_without_restore_point(env_alerts) -> None:
    assert (not alerts.undo_safe_mode(env_alerts.config)["ok"])


class _Env_AlertVersionGateTests:
    """公告的**版本区间**（2026-10-02 用户要求）。"""
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-alerts-ver-")
        self.root = Path(self.tmp.name)
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            builtin_runtime_dir=str(self.root / "runtime" / "builtin"),
        )
        self.config._config_path = str(self.root / "config.json")

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_alert_version_gate():
    env = _Env_AlertVersionGateTests()
    yield env
    env._teardown()


def test_no_range_means_all_versions(env_alert_version_gate) -> None:
    """两个都不给 = **所有版本都能收到**（重大信息 / 安全预警走这条）。"""
    item = {"id": "a", "min_version": "", "max_version": ""}
    for version in ("0.1.0", "0.7.0", "0.9.4", "1.0.0"):
        assert (alerts.version_applies(item, version)), version


def test_same_min_max_means_that_version_only(env_alert_version_gate) -> None:
    """两个都给同一个版本号 = **只有装了那个版本的人**看得到（"这个版本发的公告"）。"""
    item = {"id": "a", "min_version": "0.9.4", "max_version": "0.9.4"}
    assert (alerts.version_applies(item, "0.9.4"))
    assert (not alerts.version_applies(item, "0.9.3"))
    assert (not alerts.version_applies(item, "0.9.5"))


def test_min_only_and_max_only(env_alert_version_gate) -> None:
    only_min = {"min_version": "0.9.4", "max_version": ""}
    assert (not alerts.version_applies(only_min, "0.9.3"))
    assert (alerts.version_applies(only_min, "0.9.4"))
    assert (alerts.version_applies(only_min, "0.10.0"))

    only_max = {"min_version": "", "max_version": "0.7.9"}
    assert (alerts.version_applies(only_max, "0.7.0"))
    assert (not alerts.version_applies(only_max, "0.8.0"))


def test_shorter_version_string_still_compares(env_alert_version_gate) -> None:
    """`0.9` 这种写法也要能比（`(0,9) < (0,9,4)`）。"""
    item = {"min_version": "0.9", "max_version": ""}
    assert (not alerts.version_applies(item, "0.8.9"))
    assert (alerts.version_applies(item, "0.9.4"))


def test_unknown_local_version_does_not_block(env_alert_version_gate) -> None:
    """读不出本地版本时**不拦** —— 宁可多提示一次，也别漏掉安全预警。"""
    item = {"min_version": "0.9.4", "max_version": "0.9.4"}
    # ⚠️ 不能拿空串来模拟"读不出"：空串在实现里是"**取当前版本**兜底"（见
    # `version_applies`），于是这条断言会**跟着版本号走** —— 升到 0.9.5 之后就挂了
    # （2026-10-02 构建 0.9.5 时实测）。真正"读不出"= 解析不出任何数字。
    assert (alerts.version_applies(item, "unknown-version"))
    # 空串 = 按当前版本判断（不是"不拦"）
    assert (not alerts.version_applies({"min_version": "0.0.1", "max_version": "0.0.9"}, ""))


def test_overview_filters_by_local_version(env_alert_version_gate) -> None:
    doc = _doc([
        {"id": "old-only", "level": "info", "title": "老版本专用",
         "min_version": "0.7.0", "max_version": "0.7.9"},
        {"id": "this-version", "level": "info", "title": "本版公告",
         "min_version": "0.9.4", "max_version": "0.9.4"},
        {"id": "everyone", "level": "info", "title": "所有版本"},
    ])
    got = alerts.overview(env_alert_version_gate.config, document=doc, version="0.9.4")
    assert ([a["id"] for a in got["announcements"]] == ["this-version", "everyone"])

    got2 = alerts.overview(env_alert_version_gate.config, document=doc, version="0.7.5")
    assert ([a["id"] for a in got2["announcements"]] == ["old-only", "everyone"])


def test_critical_also_respects_version(env_alert_version_gate) -> None:
    """**防护机制同理**：critical 异常状态预警也受版本区间限制。"""
    doc = _doc([
        {"id": "c-old", "level": "critical", "title": "只对老版本",
         "max_version": "0.7.9"},
        {"id": "c-all", "level": "critical", "title": "所有版本"},
    ])
    got = alerts.overview(env_alert_version_gate.config, document=doc, version="0.9.4")
    assert ([c["id"] for c in got["critical"]] == ["c-all"])


def test_announcements_prefer_english_when_available(env_alert_version_gate) -> None:
    """英文界面用 title_en/body_en；老公告没有英文字段 ⇒ 回落中文（兼容）。"""
    doc = _doc([
        {"id": "new", "level": "info", "title": "中文标题", "body": "中文正文",
         "title_en": "English title", "body_en": "English body"},
        {"id": "old", "level": "info", "title": "老公告", "body": "老正文"},
    ])
    zh = alerts.overview(env_alert_version_gate.config, document=doc, language="zh")
    en = alerts.overview(env_alert_version_gate.config, document=doc, language="en")
    zh_rows = {r["id"]: r for r in zh["announcements"]}
    en_rows = {r["id"]: r for r in en["announcements"]}
    assert (zh_rows["new"]["title"] == "中文标题")
    assert (en_rows["new"]["title"] == "English title")
    assert (en_rows["new"]["body"] == "English body")
    assert (en_rows["old"]["title"] == "老公告"), "没有英文版的旧公告必须回落中文"


def test_critical_also_localized(env_alert_version_gate) -> None:
    doc = _doc([{"id": "c", "level": "critical", "title": "中文", "title_en": "English"}])
    got = alerts.overview(env_alert_version_gate.config, document=doc, language="en")
    assert (got["critical"][0]["title"] == "English")


def test_language_defaults_to_config(env_alert_version_gate) -> None:
    env_alert_version_gate.config.language = "en"
    try:
        doc = _doc([{"id": "a", "title": "中文", "title_en": "English"}])
        got = alerts.overview(env_alert_version_gate.config, document=doc)
        assert (got["announcements"][0]["title"] == "English")
    finally:
        env_alert_version_gate.config.language = "zh"


def test_normalize_keeps_version_fields(env_alert_version_gate) -> None:
    items = alerts.normalize(_doc([
        {"id": "x", "min_version": " 0.9.0 ", "max_version": "0.9.9"},
    ]))
    assert (items[0]["min_version"] == "0.9.0")
    assert (items[0]["max_version"] == "0.9.9")


def test_overview_filters_by_edition(env_alert_version_gate) -> None:
    """2026-11-28 用户：「公告也要区分两个版本，可以都发，也可以只发一个版本」。"""
    doc = _doc([
        {"id": "both", "level": "info", "title": "两版都发"},
        {"id": "full-only", "level": "info", "title": "只发完整版", "edition": "full"},
        {"id": "lite-only", "level": "info", "title": "只发轻量版", "edition": "lite"},
    ])
    full = alerts.overview(env_alert_version_gate.config, document=doc, edition="full")
    lite = alerts.overview(env_alert_version_gate.config, document=doc, edition="lite")
    assert ([a["id"] for a in full["announcements"]] == ["both", "full-only"])
    assert ([a["id"] for a in lite["announcements"]] == ["both", "lite-only"])


def test_critical_also_respects_edition(env_alert_version_gate) -> None:
    doc = _doc([
        {"id": "c-full", "level": "critical", "title": "完整版预警", "edition": "full"},
        {"id": "c-all", "level": "critical", "title": "两版都发"},
    ])
    got = alerts.overview(env_alert_version_gate.config, document=doc, edition="lite")
    assert ([c["id"] for c in got["critical"]] == ["c-all"])


def test_normalize_edition_defaults_to_both(env_alert_version_gate) -> None:
    items = alerts.normalize(_doc([
        {"id": "a"},
        {"id": "b", "edition": "LITE"},
        {"id": "c", "edition": "搞不清"},
    ]))
    assert ({i["id"]: i["edition"] for i in items} == {"a": "both", "b": "lite", "c": "both"})
