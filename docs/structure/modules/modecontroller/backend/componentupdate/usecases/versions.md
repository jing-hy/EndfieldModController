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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.626Z"
fingerprint: 030e410a345cd6a0484ea7801a9f9f4b2d50d5ee4bf6054e51aae11e9c516e4a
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
