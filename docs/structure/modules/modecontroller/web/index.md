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
      
revision: 11ead98bc82c57a035d6048d8af846558b769746
updated_at: "2026-12-05T10:42:29.958Z"
fingerprint: c7eb7a6aa636de67d2749ebe12a62b37816f5ec681b275f62c6e1372693f39be
source:
  - path: "frontend/src/App.vue"
    line: 2
    end_line: 2348
deps:
  - kind: call
    to: modecontroller.backend
    label: {zh: "调用后端 js_api", en: "Calls backend js_api"}
---
