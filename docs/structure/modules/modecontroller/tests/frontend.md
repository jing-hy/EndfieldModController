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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.384Z"
fingerprint: aed6f7cc735256eea125fca78d6b63de2025f297218c35493281ea4a3b21af50
source:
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
