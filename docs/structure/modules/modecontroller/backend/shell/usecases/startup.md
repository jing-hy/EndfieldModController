---
uid: cf0960b4
id: modecontroller.backend.shell.usecases.startup
parent: modecontroller.backend.shell.usecases
tags: [shell]
name: {zh: "启动顺序", en: "Startup Order"}
description:
  zh: >
      唯一一份启动链路：时间线 → 数据根搬迁 → 抢锁 → 命令行分流 → 环境清理 → 建窗 → 覆盖层待命 → 后台任务 → 就绪。步骤顺序不能重排（错一步会复现真实事故）。
      
  en: >
      唯一一份启动链路：时间线 → 数据根搬迁 → 抢锁 → 命令行分流 → 环境清理 → 建窗 → 覆盖层待命 → 后台任务 → 就绪。步骤顺序不能重排（错一步会复现真实事故）。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.376Z"
fingerprint: 66fa1062ad617ae4e3aee69d154cbfc181f97e8f8d108d07e9d798f59f8499f4
source:
  - path: "endfieldmodcontroller/usecases/app/startup.py"
apis:
  - protocol: rpc
    path: "app.run"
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
    to: modecontroller.backend.shell.usecases.overlay-wiring
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.usecases.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.usecases.shutdown
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.shell.usecases.trace
    label: {zh: "调用", en: "Calls"}
---
