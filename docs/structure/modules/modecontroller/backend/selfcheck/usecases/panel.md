---
uid: "09e86447"
id: modecontroller.backend.selfcheck.usecases.panel
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "面板体检", en: "Panel Checks"}
description:
  zh: >
      面板热键冲突与面板协议 lint。
      
  en: >
      面板热键冲突与面板协议 lint。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.373Z"
fingerprint: 8060c091cb913952be15df269914efb03e3fcf133d27991babfcd5ad8b6aec30
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/panel.py"
    line: 1
    end_line: 212
apis:
  - protocol: rpc
    path: "selfcheck.panel.checkpanelhotkeyconflicts"
    description:
      zh: >
          对外接口 check_panel_hotkey_conflicts
          
      en: >
          Public entry check_panel_hotkey_conflicts
          
  - protocol: rpc
    path: "selfcheck.panel.checkpanelprotocollint"
    description:
      zh: >
          对外接口 check_panel_protocol_lint
          
      en: >
          Public entry check_panel_protocol_lint
          
  - protocol: rpc
    path: "selfcheck.panel.checkhotkeypanel"
    description:
      zh: >
          对外接口 check_hotkey_panel
          
      en: >
          Public entry check_hotkey_panel
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
