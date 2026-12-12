---
uid: b9c9c04e
id: modecontroller.backend.shell.usecases.trace
parent: modecontroller.backend.shell.usecases
tags: [shell]
name: {zh: "启动时间线", en: "Startup Timeline"}
description:
  zh: >
      启动时间线的打点入口（吞异常，打点失败绝不挡启动）。
      
  en: >
      启动时间线的打点入口（吞异常，打点失败绝不挡启动）。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.698Z"
fingerprint: 5a4987bed10e5785b992061d0c8acab85fde8cdb85fd96b02665dc7064645280
source:
  - path: "endfieldmodcontroller/usecases/app/trace.py"
apis:
  - protocol: rpc
    path: "app.trace_mark"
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
