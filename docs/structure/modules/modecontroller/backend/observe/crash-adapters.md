---
uid: cdb53842
id: modecontroller.backend.observe.crash-adapters
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃取证的端口实现：把 usecases/crash/ports.py 的每个方法**薄转发**到 crash/*。", en: "Crash Port Adapters"}
description:
  zh: >
      崩溃取证的端口实现：把 usecases/crash/ports.py 的每个方法**薄转发**到 crash/*。
      
  en: >
      Thin forwarders from every port method to crash/*; zero decisions.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 7fa860fab211d0fd9296493e4ef14b823e3dbeffba46e572966a18507aa196e2
source:
  - path: "endfieldmodcontroller/adapters/crash_ports.py"
    line: 1
    end_line: 359
apis:
  - protocol: rpc
    path: "observe.crash-adapters.CrashPorts"
    description:
      zh: >
          CrashPorts
          
      en: >
          CrashPorts
          
deps:
  - kind: call
    to: modecontroller.backend.observe.crash-wer
    label: {zh: "WER 观测", en: "WER 观测"}
  - kind: call
    to: modecontroller.backend.observe.crash-paths
    label: {zh: "路径与进程", en: "路径与进程"}
  - kind: call
    to: modecontroller.backend.observe.crash-bundle-files
    label: {zh: "打包动作", en: "打包动作"}
---
