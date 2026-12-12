---
uid: 7c00e903
id: modecontroller.web.settings.dialog
parent: modecontroller.web.settings
tags: [frontend]
name: {zh: "设置浮窗外壳", en: "Settings dialog shell"}
description:
  zh: >
      遮罩 + 双栏 + 底栏；导航与关闭只在这里。
      
  en: >
      Overlay, columns, footer.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.780Z"
fingerprint: e9df46639a841c56f41fe19231cf950bf18af817a880f72f42b30daceaace8c9
source:
  - path: "frontend/src/components/SettingsDialog.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.settings.page
    label: {zh: "承载设置正文", en: "Hosts settings body"}
  - kind: call
    to: modecontroller.web.settings.about
    label: {zh: "切换说明", en: "Switches to about"}
  - kind: call
    to: modecontroller.web.viewmodels.use-settings-dialog
    label: {zh: "取得导航与滚动状态", en: "Gets navigation state"}
---
