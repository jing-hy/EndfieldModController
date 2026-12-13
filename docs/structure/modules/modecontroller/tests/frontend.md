---
uid: "8e108705"
id: modecontroller.tests.frontend
parent: modecontroller.tests
tags: [tests]
name: {zh: "前端基础设施", en: "Frontend Infrastructure"}
description:
  zh: >
      组件 import 完整性、i18n 分片合并、主题色、更新徽标、打开路径。测的是"所有页面共用的那层"；具体页面的行为在各自域里。
      
  en: >
      Component import integrity, i18n shard merging, theme colors, update badge, open-path fallbacks: the cross-page basics; per-page behaviour lives in its domain group.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.004Z"
fingerprint: f660c29e59b80320d4bcda4dccd14af0ee2492725fe41271669e2fc9e81d1227
source:
  - path: "tests/frontend/test_open_path_fallback.py"
  - path: "tests/frontend/test_open_path_target.py"
  - path: "tests/frontend/test_theme_base_accent.py"
  - path: "tests/frontend/test_update_badge_frontend.py"
apis:
  - protocol: rpc
    path: "frontend.test_open_path_fallback.api"
    description:
      zh: >
          api 的对外入口。
          
      en: >
          Public entry api of Frontend Infrastructure.
          
  - protocol: rpc
    path: "frontend.test_open_path_fallback.test_missing_controller_dir_falls_back_to_existing_parent"
    description:
      zh: >
          test_missing_controller_dir_falls_back_to_existing_parent 的对外入口。
          
      en: >
          Public entry test_missing_controller_dir_falls_back_to_existing_parent of Frontend Infrastructure.
          
  - protocol: rpc
    path: "frontend.test_open_path_fallback.test_without_fallback_it_still_reports_missing"
    description:
      zh: >
          test_without_fallback_it_still_reports_missing 的对外入口。
          
      en: >
          Public entry test_without_fallback_it_still_reports_missing of Frontend Infrastructure.
          
  - protocol: rpc
    path: "frontend.test_open_path_fallback.test_existing_dir_is_opened_directly"
    description:
      zh: >
          test_existing_dir_is_opened_directly 的对外入口。
          
      en: >
          Public entry test_existing_dir_is_opened_directly of Frontend Infrastructure.
          
  - protocol: rpc
    path: "frontend.test_open_path_target.test_truncates_log_field_tail"
    description:
      zh: >
          `…launch.log info=… sha256=…` → 只留 `…launch.log`。
          
      en: >
          Public entry test_truncates_log_field_tail of Frontend Infrastructure.
          
  - protocol: rpc
    path: "frontend.test_open_path_target.test_keeps_real_paths_with_spaces"
    description:
      zh: >
          含空格的正常路径不许被误截（只认已知字段名 + 等号）。
          
      en: >
          Public entry test_keeps_real_paths_with_spaces of Frontend Infrastructure.
          
deps:
  - kind: reference
    to: modecontroller.web
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
