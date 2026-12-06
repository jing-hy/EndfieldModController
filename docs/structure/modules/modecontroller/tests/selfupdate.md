---
uid: eec82554
id: modecontroller.tests.selfupdate
parent: modecontroller.tests
tags: [tests]
name: {zh: "自更新", en: "Self-update"}
description:
  zh: >
      自更新查询 / 下载 / 替换、更新通道与公告订阅、更新估算、网页回退、版本号语义（beta 大于上一版本）。更新链坏了用户就收不到修好。
      
  en: >
      Self-update query / download / replace, update channel and announcement feeds, estimate, web fallbacks, version semantics. If this breaks users never receive fixes.
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.443Z"
fingerprint: ee09c19e6da967388aa9607137f89dc0b79c0a13b26a5360970bba3ad916e828
source:
  - path: "tests/selfupdate/test_app_update_cache.py"
  - path: "tests/selfupdate/test_explicit_update_not_blocked.py"
  - path: "tests/selfupdate/test_feed_addon_toggle.py"
  - path: "tests/selfupdate/test_feed_auto_disable.py"
  - path: "tests/selfupdate/test_feed_known_good_versions.py"
  - path: "tests/selfupdate/test_selfupdate_forensics.py"
  - path: "tests/selfupdate/test_selfupdate_ineffective.py"
  - path: "tests/selfupdate/test_selfupdate_stale.py"
  - path: "tests/selfupdate/test_selfupdate_template.py"
  - path: "tests/selfupdate/test_update_channel.py"
  - path: "tests/selfupdate/test_update_entry_conflict.py"
  - path: "tests/selfupdate/test_update_estimate.py"
  - path: "tests/selfupdate/test_version_beta.py"
  - path: "tests/selfupdate/test_web_fallback.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.upkeep.self-update
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.update
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
