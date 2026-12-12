---
uid: a197cf4f
id: modecontroller.backend.sbm.interface.inject
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "注入原语", en: "Injection Primitives"}
description:
  zh: >
      按进程名找 PID、枚举目标进程已加载模块、远程线程 LoadLibraryW、检查退出码、等进程与等模块。
      
  en: >
      Find a PID by image name, enumerate loaded modules, LoadLibraryW via a remote thread, check the exit code, wait for process and module.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.570Z"
fingerprint: 6ecf9e747b8b15538787abb82eafa5fc2f9ae4c0f25eb2e6ce3e06121f0bc68a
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
