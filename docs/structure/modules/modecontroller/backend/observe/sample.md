---
uid: b1d0f00d
id: modecontroller.backend.observe.sample
parent: modecontroller.backend.observe
tags: [sample]
name: {zh: "运行时采样", en: "Runtime Sampling"}
description:
  zh: >
      在游戏跑着时低成本采样：工作集、线程数、非系统路径的已加载模块 —— 按时间线追加，好让后来的崩溃包看到“崩之前变了什么”，而不只是最终状态。
      
  en: >
      Sample the running game cheaply: working set, thread count, loaded modules outside system paths — appended as a timeline so a later crash bundle shows what changed before it, not just the final state.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.363Z"
fingerprint: 2d3d68accfc6c016c9f748b4eef9e6ff3ae899e706c290d481620a13e4f0e1e5
source:
  - path: "endfieldmodcontroller/watchsample.py"
    line: 230
    end_line: 278
  - path: "endfieldmodcontroller/watchsample.py"
    line: 318
    end_line: 333
apis:
  - protocol: rpc
    path: "sample"
    description:
      zh: >
          对运行中的游戏做一次低成本采样：工作集、线程数、非系统模块。
          
      en: >
          Cheap runtime sample of the running game: working set, thread count, non-system modules.
          
  - protocol: rpc
    path: "summarise"
    description:
      zh: >
          把采样时间线变成崩溃报告里展示的那几行。
          
      en: >
          Turn the sampled timeline into the lines a crash report shows.
          
---
