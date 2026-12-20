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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: b36c228f7f0951abec4c66a4c0b8b9e89999d2092ae87035698191660e79dc10
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/panel.py"
    line: 1
    end_line: 244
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
