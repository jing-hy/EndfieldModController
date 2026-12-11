---
uid: b1d1300e
id: modecontroller.web.boot
parent: modecontroller.web
tags: [boot]
name: {zh: "启动与绑定", en: "Boot & Bindings"}
description:
  zh: >
      前端入口（Vue）：main.js 挂载 + index.html 的 head 内联主题（防止首屏闪默认色）。
      
  en: >
      Frontend entry: main.js mount plus the inline theme script in index.html (prevents a flash of the default colour).
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.562Z"
fingerprint: caa7aefcd8dd081464644f72ee7a0ae920d30bfb510e39c813e732c9116ba2a5
source:
  - path: "frontend/index.html"
    line: 1
    end_line: 33
  - path: "frontend/src/main.js"
    line: 1
    end_line: 12
apis:
  - protocol: rpc
    path: "web.boot"
    description:
      zh: >
          开机：加载页至少停留一小段、先让出一次绘制、拉状态，再决定该弹哪些窗。
          
      en: >
          Startup: keep the splash up for a minimum, yield one paint, load state, then decide which popups are due.
          
  - protocol: rpc
    path: "web.bind"
    description:
      zh: >
          接好所有按钮、输入与全局事件。
          
      en: >
          Wire every button, input and global handler.
          
  - protocol: rpc
    path: "web.splashMsg"
    description:
      zh: >
          更新加载页文案 / 淡出它。
          
      en: >
          Update the splash text / fade it out.
          
deps:
  - kind: reference
    to: modecontroller.web
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.viewmodels.use-crash-watch
    label: {zh: "启动崩溃轮询", en: "Starts crash watch"}
  - kind: reference
    to: modecontroller.web.tour
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.ui-automation
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.theme
    label: {zh: "入口加载样式令牌", en: "Loads the style tokens"}
---
