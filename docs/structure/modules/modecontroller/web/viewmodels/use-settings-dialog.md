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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:38.154Z"
fingerprint: c15786a8730f7913d9dc411eabefecbd30addb439fa38f667e9d9db205208f2a
source:
  - path: "frontend/src/viewmodels/useSettingsDialog.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useSettingsDialog.useSettingsDialog"
    description:
      zh: >
          useSettingsDialog 的对外入口。
      en: >
          Public entry useSettingsDialog of Settings dialog flow.
deps:
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "读版本号", en: "Reads version"}
---
