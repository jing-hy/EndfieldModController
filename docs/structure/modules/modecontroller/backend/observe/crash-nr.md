---
uid: "1413e537"
id: modecontroller.backend.observe.crash-nr
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "NR（神经渲染）链路判据：引擎版本 × 驱动矩阵、provider 冲突、evaluate 崩溃、开关抖动。", en: "Neural Rendering Observations"}
description:
  zh: >
      NR（神经渲染）链路判据：引擎版本 × 驱动矩阵、provider 冲突、evaluate 崩溃、开关抖动。
      
  en: >
      Engine x driver matrix, duplicate providers, evaluate crashes inside the NR runtime, on-off flapping.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.784Z"
fingerprint: 69ca6b207f9e0cebe09b00642c540607bd2cdef8fbdc857980142e6c969d9d2c
source:
  - path: "endfieldmodcontroller/crash/nr.py"
    line: 1
    end_line: 262
apis:
  - protocol: rpc
    path: "nr_engine_driver_mismatch"
    description:
      zh: >
          nr_engine_driver_mismatch
          
      en: >
          nr_engine_driver_mismatch
          
  - protocol: rpc
    path: "nr_provider_conflict"
    description:
      zh: >
          nr_provider_conflict
          
      en: >
          nr_provider_conflict
          
  - protocol: rpc
    path: "nr_evaluate_crash"
    description:
      zh: >
          nr_evaluate_crash
          
      en: >
          nr_evaluate_crash
          
---
