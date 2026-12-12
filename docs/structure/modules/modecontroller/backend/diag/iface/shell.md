---
uid: 14733db3
id: modecontroller.backend.diag.iface.shell
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "脚本执行", en: "Shell"}
description:
  zh: >
      PowerShell 运行与超时（永远不抛）。
      
  en: >
      PowerShell 运行与超时（永远不抛）。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.708Z"
fingerprint: cc1aa6d264621a82c279e4beb51e8912e1106997c068e823b972bb144a771dbc
source:
  - path: "endfieldmodcontroller/diag/shell.py"
    line: 1
    end_line: 37
apis:
  - protocol: rpc
    path: "powershell"
    description:
      zh: >
          对外接口 powershell
          
      en: >
          Public entry powershell
          
---
