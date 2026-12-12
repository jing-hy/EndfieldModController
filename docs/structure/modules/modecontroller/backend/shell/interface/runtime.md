---
uid: cd7979e9
id: modecontroller.backend.shell.interface.runtime
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "进程运行时", en: "Process Runtime"}
description:
  zh: >
      时钟、事件、线程、atexit、硬退出（os._exit）、stdout 编码。
      
  en: >
      时钟、事件、线程、atexit、硬退出（os._exit）、stdout 编码。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.564Z"
fingerprint: 04757eeced37d344984fd199f7181858ea542edbeb806efa74881d9055e86e59
source:
  - path: "endfieldmodcontroller/shell/runtime.py"
apis:
  - protocol: rpc
    path: "shell.runtime.hard_exit"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "shell.runtime.new_event"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
