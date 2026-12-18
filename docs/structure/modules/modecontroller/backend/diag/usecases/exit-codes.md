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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.694Z"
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
