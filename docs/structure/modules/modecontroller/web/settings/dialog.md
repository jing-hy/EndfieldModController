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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.778Z"
fingerprint: 4a0c4548998d97057632711c9eedf58dcce4d642152396e6d32b49a32cdc3cc3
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
