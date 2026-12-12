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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.686Z"
fingerprint: ee2154fb54397815a2ec27115444ca2981420b2303ad5da61ce609e7f36130a9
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
