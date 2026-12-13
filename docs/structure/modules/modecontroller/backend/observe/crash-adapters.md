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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.958Z"
fingerprint: 40bb2e274f5ffc830ae1f5ebbe9eda1eb9ccbb3980e7bd6707a6fadf74617874
source:
  - path: "endfieldmodcontroller/adapters/crash_ports.py"
    line: 1
    end_line: 349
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
