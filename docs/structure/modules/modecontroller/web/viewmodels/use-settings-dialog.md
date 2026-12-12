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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.033Z"
fingerprint: e005d5efa68f3221be3df1446b340c5f52595df1569ef68467ceebfa6fb01c00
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
