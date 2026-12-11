---
uid: 05e18ab2
id: modecontroller.web.viewmodels.use-settings-dialog
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "设置浮窗编排", en: "Settings dialog flow"}
description:
  zh: >
      左栏高亮与滚动联动、设置与说明切换、Esc 与焦点归还。
      
  en: >
      Rail highlight, scroll sync, focus return.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.106Z"
fingerprint: c15786a8730f7913d9dc411eabefecbd30addb439fa38f667e9d9db205208f2a
source:
  - path: "frontend/src/viewmodels/useSettingsDialog.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "读版本号", en: "Reads version"}
---
