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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.509Z"
fingerprint: 3314d0ac04fef4d4d2de3fe2349b3cfbf23544362eae51dbf484dc7d87837112
source:
  - path: "endfieldmodcontroller/adapters/crash_ports.py"
    line: 1
    end_line: 349
apis: []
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
