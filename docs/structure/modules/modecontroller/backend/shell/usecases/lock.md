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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 63dfeffb010d5bf6b3b092aa54a7a9b819c2ede8e1106c3cdf15ab9d7383247f
source:
  - path: "endfieldmodcontroller/usecases/app/lock.py"
    line: 1
    end_line: 115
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
