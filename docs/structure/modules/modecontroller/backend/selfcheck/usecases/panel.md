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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.835Z"
fingerprint: 4480e9b9b0ae66f56e4efcd7be2e80409325df80bb438eabf29ad09e099517d0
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
