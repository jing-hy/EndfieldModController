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
      
revision: 5ab3199b627be2911ff87c6a821aa7fe5c883fd6
updated_at: "2026-12-06T02:38:41.860Z"
fingerprint: 4e6044ee00fce55e66fca72e5cdb38d0afedfdda0b726aab42b4fa999ea03b61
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
    to: modecontroller.web.crash-poll
    label: {zh: "导入并使用", en: "Imports and uses"}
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
