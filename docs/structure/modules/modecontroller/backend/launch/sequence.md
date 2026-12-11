---
uid: cb11ce77
id: modecontroller.backend.launch.sequence
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "启动序列", en: "Launch Sequence"}
description:
  zh: >
      启动序列本体：环境、命令行、预览与真实启动、官方 GUI。
      
  en: >
      The launch sequence itself.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.335Z"
fingerprint: 97a3fe012832a626ae773b6a6b48e09cf370f8e4f25e970cdd80812ff6ea687a
source:
  - path: "endfieldmodcontroller/launch/sequence.py"
    line: 1
    end_line: 46
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.adapters
    label: {zh: "组合根注入端口实现", en: "Injects port adapters"}
  - kind: call
    to: modecontroller.backend.launch.bootstrap
    label: {zh: "转调用例层", en: "Calls the use case"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "启动参数类型", en: "Launch argument types"}
---
