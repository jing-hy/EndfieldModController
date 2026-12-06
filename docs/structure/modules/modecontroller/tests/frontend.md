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
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.274Z"
fingerprint: c88219eac446ef2897e0414a5d33c4a1e661e8c412d14b64ecbda7df18dc1e7e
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
