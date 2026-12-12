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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.639Z"
fingerprint: bc337305eaa95ead2c497818cc5f9ddf6970f8c1f13aa63012907c2c7810f220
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
