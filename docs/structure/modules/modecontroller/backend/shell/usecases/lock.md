---
uid: 8af62e75
id: modecontroller.backend.shell.usecases.lock
parent: modecontroller.backend.shell.usecases
tags: [shell]
name: {zh: "单实例判定", en: "Single-Instance Decision"}
description:
  zh: >
      锁里那个 PID 是不是还活着（同指纹 / PID 被复用 / 窗口还在），残骸就接管并写一行说明；退出时内容还是自己的才删。
      
  en: >
      锁里那个 PID 是不是还活着（同指纹 / PID 被复用 / 窗口还在），残骸就接管并写一行说明；退出时内容还是自己的才删。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.565Z"
fingerprint: 39aa595f2124a0f072d94d3ca0c8dd54ce39f6a22c1cf80e72742367192338ab
source:
  - path: "endfieldmodcontroller/usecases/app/lock.py"
apis:
  - protocol: rpc
    path: "app.already_running"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "app.release_lock"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.shell.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
