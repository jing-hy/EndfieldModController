---
uid: a197cf4f
id: modecontroller.backend.sbm.interface.inject
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "注入原语", en: "Injection Primitives"}
description:
  zh: >
      按进程名找 PID、枚举目标进程已加载模块（区分「读不到」与「没有」）、远程线程 LoadLibraryW、检查退出码、等进程与判 IL2CPP 就绪（读不到模块时改用游戏窗口作证据）。
      
  en: >
      Find a PID by image name, enumerate loaded modules (telling read failure from absence), LoadLibraryW via a remote thread, check the exit code, wait for the process and decide IL2CPP readiness (falls back to the game window when modules are unreadable).
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.971Z"
fingerprint: 6b3922dac510de694559a015af701ebd507412b9670d87f249d7d000dc0dc8a7
source:
  - path: "endfieldmodcontroller/sbm/inject.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.inject.find_process_id"
    description:
      zh: >
          按映像名找 PID。
          
      en: >
          Find a PID by image name.
          
  - protocol: rpc
    path: "sbm.inject.list_process_modules"
    description:
      zh: >
          枚举目标进程已加载模块。
          
      en: >
          Enumerate modules loaded in the target process.
          
  - protocol: rpc
    path: "sbm.inject.inject_dll"
    description:
      zh: >
          把 DLL 注进目标进程。
          
      en: >
          Inject a DLL into the target process.
          
---
