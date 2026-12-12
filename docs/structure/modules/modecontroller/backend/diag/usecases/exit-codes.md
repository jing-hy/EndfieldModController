---
uid: b9d79603
id: modecontroller.backend.diag.usecases.exit-codes
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "退出码解释", en: "Exit Codes"}
description:
  zh: >
      NTSTATUS 表、折无符号、正常退出判据。
      
  en: >
      NTSTATUS 表、折无符号、正常退出判据。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.713Z"
fingerprint: f7702491f9cbd1dbe46623378a60b481a47a5937e6279b60125b3b77476e0dc9
source:
  - path: "endfieldmodcontroller/usecases/diag/exit_codes.py"
    line: 1
    end_line: 88
apis:
  - protocol: rpc
    path: "describe_exit_code"
    description:
      zh: >
          对外接口 describe_exit_code
          
      en: >
          Public entry describe_exit_code
          
  - protocol: rpc
    path: "describe_reason"
    description:
      zh: >
          对外接口 describe_reason
          
      en: >
          Public entry describe_reason
          
  - protocol: rpc
    path: "is_normal_exit_reason"
    description:
      zh: >
          对外接口 is_normal_exit_reason
          
      en: >
          Public entry is_normal_exit_reason
          
---
