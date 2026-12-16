---
uid: 0c98f5e1
id: modecontroller.backend.sbm.usecases.inject
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "注入编排（唯一顺序）", en: "Injection Orchestration (Single Sequence)"}
description:
  zh: >
      开关开 → DLL 在位 → 等进程 → 等 GameAssembly 就绪 → 进程里已有就跳过 → 注入 → 轮询插件状态 → 落盘与记日志。
      
  en: >
      Switch on, DLL present, wait for process, wait for GameAssembly, skip if already loaded, inject, poll plugin state, persist and log.
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T15:43:48.263Z"
fingerprint: ab98f39f88c5ba0e06d28e6e16038f961832d2ea458644bda159b6e625375ae5
source:
  - path: "endfieldmodcontroller/usecases/sbm/inject.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.inject.start_injection"
    description:
      zh: >
          后台等待并注入。
          
      en: >
          Wait and inject in the background.
          
  - protocol: rpc
    path: "sbm.inject.inject_once"
    description:
      zh: >
          同步注入一次。
          
      en: >
          Inject once synchronously.
          
  - protocol: rpc
    path: "sbm.inject.describe"
    description:
      zh: >
          三级判据文案。
          
      en: >
          Three-level verdict message.
          
---
