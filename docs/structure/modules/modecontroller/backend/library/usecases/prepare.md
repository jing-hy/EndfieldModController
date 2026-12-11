---
uid: 1035a9fb
id: modecontroller.backend.library.usecases.prepare
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "运行时准备", en: "Runtime Preparation"}
description:
  zh: >
      扫描→打补丁→生成→体检的一步到底顺序。
      
  en: >
      扫描→打补丁→生成→体检的一步到底顺序。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.016Z"
fingerprint: 9261dd67d57248a0eeff372a607f2e1f13f2e03107271dbaa016c248639fb81b
source:
  - path: "endfieldmodcontroller/usecases/library/prepare.py"
    line: 1
    end_line: 73
apis:
  - protocol: rpc
    path: "prepare_runtime"
    description:
      zh: >
          对外接口 prepare_runtime
          
      en: >
          Public entry prepare_runtime
          
deps:
  - kind: call
    to: modecontroller.backend.library.usecases.controller
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.library.usecases.deps
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.library.usecases.hotkeys
    label: {zh: "同层用例", en: "sibling use case"}
---
