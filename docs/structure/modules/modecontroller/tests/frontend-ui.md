---
uid: d7ef773d
id: modecontroller.tests.frontend-ui
parent: modecontroller.tests
tags: [tests, frontend]
name: {zh: "前端行为用例", en: "Frontend Behaviour Tests"}
description:
  zh: >
      frontend/tests/*.test.js：vitest + @vue/test-utils + jsdom。真挂载组件后断言**状态、后端调用（bridge.call 的方法与参数）、状态迁移、计算样式**，不读源码文本、不逐字断言界面文案。入口独立（cd frontend && npm test），run_tests.py 全量时自动带上。
      
  en: >
      frontend/tests/*.test.js: vitest + @vue/test-utils + jsdom. Mounts components and asserts state, backend calls (bridge.call method and args), state transitions and computed styles — never source text, never literal UI copy. Separate entry (cd frontend && npm test); the full run_tests.py run includes it.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.004Z"
fingerprint: 65a1f172ce2d1aa19d43db655a7b8400f3a37b35da4fa820a2acbf80d1cd8eec
source:
  - path: "frontend/tests/app-nav.test.js"
  - path: "frontend/tests/deps-progress.test.js"
  - path: "frontend/tests/i18n.test.js"
  - path: "frontend/tests/launch-reshade-lock.test.js"
  - path: "frontend/tests/launch-switch-persist.test.js"
  - path: "frontend/tests/loading-state.test.js"
  - path: "frontend/tests/main-entry.test.js"
  - path: "frontend/tests/menu-actions.test.js"
  - path: "frontend/tests/no-unresolved-components.test.js"
  - path: "frontend/tests/overlay-entry.test.js"
  - path: "frontend/tests/overlay-panel.test.js"
  - path: "frontend/tests/settings-dialog.test.js"
  - path: "frontend/tests/setup.js"
  - path: "frontend/tests/store-detail-image-slow-load.test.js"
  - path: "frontend/tests/store-detail-images.test.js"
  - path: "frontend/tests/store-page-state.test.js"
  - path: "frontend/tests/store-refresh-lightbox.test.js"
  - path: "frontend/tests/store-scroll-restore.test.js"
  - path: "frontend/tests/store-scroll-speed-format.test.js"
  - path: "frontend/tests/store-update-all.test.js"
  - path: "frontend/tests/theme-base-accent.test.js"
  - path: "frontend/tests/tour-targets.test.js"
  - path: "frontend/tests/ui-automation.test.js"
  - path: "frontend/tests/update-badge.test.js"
  - path: "frontend/vitest.config.js"
apis:
  - protocol: file
    path: "test"
    description:
      zh: >
          纯数据/配置：前端行为用例；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Frontend Behaviour Tests); nothing callable, values are read directly.
          
deps:
  - kind: reference
    to: modecontroller.web
    label: {zh: "前端行为用例", en: "Frontend behaviour tests"}
---
