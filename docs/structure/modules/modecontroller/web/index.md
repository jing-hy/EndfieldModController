---
uid: b1c0a002
id: modecontroller.web
parent: modecontroller
tags: [frontend, ui]
name: {zh: "前端界面", en: "Web UI"}
description:
  zh: >
      前端根（Vue）：App.vue 负责侧边栏布局、页签切换、公告条、首启弹窗、拖放宿主与全局弹窗/提示宿主。
      
  en: >
      Frontend root (Vue): App.vue holds the sidebar layout, tab switching, notices, first-run dialog, drag-drop host and the global dialog/toast hosts.
      
revision: 3b2f33c43b7b6fbbb844de74512d6fe2d99d8419
updated_at: "2026-12-04T16:41:16.744Z"
fingerprint: b65ad90ae824c4949cef086d46fa64b358852925e0ded1411b2ae6ff2e0ced47
source:
  - path: "frontend/src/App.vue"
    line: 2
    end_line: 2320
deps:
  - kind: call
    to: modecontroller.backend
    label: {zh: "调用后端 js_api", en: "Calls backend js_api"}
---
