---
uid: 15bf3e82
id: modecontroller.backend.observe.crash-wer
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "Windows WER 报告：读出故障模块与异常代码（崩溃最硬的一手材料）。", en: "WER Observations"}
description:
  zh: >
      Windows WER 报告：读出故障模块与异常代码（崩溃最硬的一手材料）。
      
  en: >
      Reads Windows Error Reporting files: faulting module, exception code and data in plain language.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.513Z"
fingerprint: 27577fd8088905da0d6c249058b438d1f670211b6a4e71c92245b490b1bd9534
source:
  - path: "endfieldmodcontroller/crash/wer.py"
    line: 1
    end_line: 143
apis:
  - protocol: rpc
    path: "wer_crash_modules"
    description:
      zh: >
          wer_crash_modules
          
      en: >
          wer_crash_modules
          
  - protocol: rpc
    path: "wer_exception_detail"
    description:
      zh: >
          wer_exception_detail
          
      en: >
          wer_exception_detail
          
deps:
  - kind: reference
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "用常量表", en: "用常量表"}
---
