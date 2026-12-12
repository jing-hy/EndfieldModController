---
uid: 262b3053
id: modecontroller.backend.shell.usecases.shutdown
parent: modecontroller.backend.shell.usecases
tags: [shell]
name: {zh: "退出顺序", en: "Shutdown Order"}
description:
  zh: >
      唯一一份退出链路：覆盖层收尾 → 接口收尾 → 还锁 → 硬退出。还锁必须在 os._exit 之前显式做。
      
  en: >
      唯一一份退出链路：覆盖层收尾 → 接口收尾 → 还锁 → 硬退出。还锁必须在 os._exit 之前显式做。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.579Z"
fingerprint: 23a8cdd777fcdaba0babc954ee8de8c098375b4be2fee6fb659655e5b1c3f72a
source:
  - path: "endfieldmodcontroller/usecases/app/shutdown.py"
apis:
  - protocol: rpc
    path: "app.shutdown_run"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.shell.usecases.lock
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
