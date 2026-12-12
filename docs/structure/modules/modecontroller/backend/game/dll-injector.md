---
uid: b1d1000a
id: modecontroller.backend.game.dll-injector
parent: modecontroller.backend.game
tags: [inject]
name: {zh: "DLL 注入器", en: "DLL Injector"}
description:
  zh: >
      一个精简的 Win32 DLL 注入器：按 exe 名找进程、打开、分配并写入 dll 路径、远程建线程；另含“等进程起来再注入”的辅助函数。
      
  en: >
      A minimal Win32 DLL injector: find a process by executable name, open it, allocate and write the dll path, and create a remote thread — plus the wait-and-inject helper used when a process is still starting up.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.514Z"
fingerprint: f1c524284075c5c84561833856b17698b21daea54802c93a4b2616669d9da48f
source:
  - path: "endfieldmodcontroller/injector.py"
    line: 121
    end_line: 165
  - path: "endfieldmodcontroller/injector.py"
    line: 168
    end_line: 180
apis:
  - protocol: rpc
    path: "injector.inject_dll"
    description:
      zh: >
          往进程里注入一个 dll：打开、分配、写入路径、远程建线程 —— 带正确的 64 位 `argtypes`。
          
      en: >
          Inject a dll into a process: open, allocate, write the path, remote thread — with correct 64-bit argtypes.
          
  - protocol: rpc
    path: "injector.wait_and_inject"
    description:
      zh: >
          等进程出现再注入（我们自己拉起它时走这条）。
          
      en: >
          Wait for a process to appear and then inject (used when we start it ourselves).
          
---
