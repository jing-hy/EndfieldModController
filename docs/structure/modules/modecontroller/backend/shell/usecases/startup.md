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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f307dc2bc26f85bc404ba63cef455ff2ddadc93ecb8651b67f488e9a4e7fdd03
source:
  - path: "endfieldmodcontroller/usecases/app/startup.py"
    line: 1
    end_line: 167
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
