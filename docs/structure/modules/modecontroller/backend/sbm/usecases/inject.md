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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.972Z"
fingerprint: 527e60a2a4cd699ed14e71367fb9fac01a065a295a87e8bfdf78f0018233912c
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
