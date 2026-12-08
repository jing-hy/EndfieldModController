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
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T17:08:10.681Z"
fingerprint: d933536f8ca0eac5babadd0585b52df1a15bdffe45b66256a2086c867058ee7c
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
