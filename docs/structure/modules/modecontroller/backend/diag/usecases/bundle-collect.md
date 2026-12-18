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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.690Z"
fingerprint: f438a448fa5aefc84efd31f41c5d1958609f1288e7aa39ccde066d1292fcfc6f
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
