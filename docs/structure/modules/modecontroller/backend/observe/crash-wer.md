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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 0f575d67d95b53f47058c75a77779fe65147345b3e34f97e96efeb02aba03a24
source:
  - path: "endfieldmodcontroller/crash/wer.py"
    line: 1
    end_line: 145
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
