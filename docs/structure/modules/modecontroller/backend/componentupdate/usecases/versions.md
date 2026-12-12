---
uid: "16e98093"
id: modecontroller.backend.componentupdate.usecases.versions
parent: modecontroller.backend.componentupdate.usecases
tags: [refactor-v2]
name: {zh: "组件版本汇总", en: "Component Version Roll-up"}
description:
  zh: >
      本机各组件版本口径 + Lite 过滤。
      
  en: >
      Local version semantics per component plus Lite filtering.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.485Z"
fingerprint: 230f23faff1915798f5eb237b0420a1b872166c79cf59d544ac3f8575c5ba471
source:
  - path: "endfieldmodcontroller/usecases/componentupdate/versions.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.versions.component_versions"
    description:
      zh: >
          汇总本机版本。
          
      en: >
          Roll up local versions.
          
---
