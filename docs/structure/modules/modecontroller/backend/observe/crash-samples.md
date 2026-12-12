---
uid: 9670d28c
id: modecontroller.backend.observe.crash-samples
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "运行时采样：把「每 5 秒一张照片」需要的那几个路径组装好，交给 watchsample。", en: "Sampling & Injection Timeline"}
description:
  zh: >
      运行时采样：把「每 5 秒一张照片」需要的那几个路径组装好，交给 watchsample。；注入现场时间线（五个时机各一张照片）：薄转发到 injecttrace。
      
  en: >
      Five injection snapshots across the launch plus a 5-second runtime sample.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.671Z"
fingerprint: 61d0292cadd368094e3eda9ac1dc79635d5be6afc2e6c3f1bc1077d28fdc655a
source:
  - path: "endfieldmodcontroller/crash/samples.py"
    line: 1
    end_line: 41
  - path: "endfieldmodcontroller/crash/timeline.py"
    line: 1
    end_line: 30
apis:
  - protocol: rpc
    path: "sample_runtime"
    description:
      zh: >
          sample_runtime
          
      en: >
          sample_runtime
          
  - protocol: rpc
    path: "record_phase"
    description:
      zh: >
          record_phase
          
      en: >
          record_phase
          
---
