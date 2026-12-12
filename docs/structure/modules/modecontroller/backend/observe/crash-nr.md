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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.670Z"
fingerprint: 57e88a4f1b75979e7a01861cc9a7911281776e431be89ada2e77d55936da1a21
source:
  - path: "endfieldmodcontroller/crash/nr.py"
    line: 1
    end_line: 269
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
