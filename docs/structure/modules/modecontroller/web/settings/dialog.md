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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.434Z"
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
