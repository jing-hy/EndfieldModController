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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T15:22:08.153Z"
fingerprint: 1de3f83272bf6bb33ce5792b7f7f05968be2f5bfcc7b14bb4d042255a3b01433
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
