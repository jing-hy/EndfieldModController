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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.020Z"
fingerprint: a0917060e161911e58583defaf02f80cb2e7f120f4b24ec1549bfb06bd1b94fc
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
apis:
  - protocol: rpc
    path: "selfupdate.test_app_update_cache.test_app_update_api_defaults_to_force"
    description:
      zh: >
          ★ 用户主动点的入口靠的就是这个默认值 ⇒ 它必须是"强制查"。
          
      en: >
          Public entry test_app_update_api_defaults_to_force of Self-update.
          
  - protocol: rpc
    path: "selfupdate.test_app_update_cache.test_fresh_cache_is_reused_when_allowed"
    description:
      zh: >
          缓存新鲜 + 允许用缓存 ⇒ 复用结论，**一次网络都不打**。
          
      en: >
          Public entry test_fresh_cache_is_reused_when_allowed of Self-update.
          
  - protocol: rpc
    path: "selfupdate.test_app_update_cache.test_force_ignores_a_stale_conclusion"
    description:
      zh: >
          ★ 强制查必须忽略缓存里的旧结论 —— 这正是用户那次"只能更到 1.0.7"的现场。
          
      en: >
          Public entry test_force_ignores_a_stale_conclusion of Self-update.
          
  - protocol: rpc
    path: "selfupdate.test_app_update_cache.test_expired_cache_is_not_reused"
    description:
      zh: >
          超过 6 小时的缓存不算数（否则会永远卡在旧结论上）。
          
      en: >
          Public entry test_expired_cache_is_not_reused of Self-update.
          
  - protocol: rpc
    path: "selfupdate.test_explicit_update_not_blocked.test_ensure_all_accepts_force"
    description:
      zh: >
          `ensure_all` 与四个 `ensure_*` 都要接受 `force`（关键词参数）。
          
      en: >
          Public entry test_ensure_all_accepts_force of Self-update.
          
  - protocol: rpc
    path: "selfupdate.test_explicit_update_not_blocked.test_local_copy_short_circuits_the_online_check"
    description:
      zh: >
          ★ 关着「自动更新依赖」+ 本地已就位 ⇒ **一次网络都不发**。
          
      en: >
          Public entry test_local_copy_short_circuits_the_online_check of Self-update.
          
deps:
  - kind: reference
    to: modecontroller.backend.appupdate.facade
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.update
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
