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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.637Z"
fingerprint: 0914c87db575fb3b8b3ee1451cf910482cda761940809ebc7a3df84a90d42e05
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
