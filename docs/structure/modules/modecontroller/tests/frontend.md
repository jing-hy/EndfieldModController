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
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.436Z"
fingerprint: 322907e5af1076401b9f0f3e6b9e8c95c01ed8afca5a7715d6f7a13a684cd5c3
source:
  - path: "tests/frontend/test_frontend_components.py"
  - path: "tests/frontend/test_frontend_loading_state.py"
  - path: "tests/frontend/test_frontend_menu_actions.py"
  - path: "tests/frontend/test_frontend_settings_dialog.py"
  - path: "tests/frontend/test_frontend_store_keepalive.py"
  - path: "tests/frontend/test_frontend_store_update_all.py"
  - path: "tests/frontend/test_frontend_tour_targets.py"
  - path: "tests/frontend/test_language_switch.py"
  - path: "tests/frontend/test_open_path_fallback.py"
  - path: "tests/frontend/test_open_path_target.py"
  - path: "tests/frontend/test_theme_base_accent.py"
  - path: "tests/frontend/test_update_badge_frontend.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.web
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
