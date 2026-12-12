---
uid: "63199e89"
id: modecontroller.backend.diag.usecases.bundle-collect
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "诊断包收料", en: "Bundle Collection"}
description:
  zh: >
      往 zip 放什么、每项怎么留痕。
      
  en: >
      往 zip 放什么、每项怎么留痕。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.516Z"
fingerprint: eecc791057374741470d8a9bca19faf2601922b0688e7a7f53a32f7fb8051fc3
source:
  - path: "endfieldmodcontroller/usecases/diag/bundle_collect.py"
    line: 1
    end_line: 352
apis:
  - protocol: rpc
    path: "zip_tracked"
    description:
      zh: >
          对外接口 zip_tracked
          
      en: >
          Public entry zip_tracked
          
  - protocol: rpc
    path: "collect_runtime_logs"
    description:
      zh: >
          对外接口 collect_runtime_logs
          
      en: >
          Public entry collect_runtime_logs
          
  - protocol: rpc
    path: "collect_game_products"
    description:
      zh: >
          对外接口 collect_game_products
          
      en: >
          Public entry collect_game_products
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.diag.usecases.collect
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.graphics
    label: {zh: "同层用例", en: "sibling use case"}
---
