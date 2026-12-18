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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.659Z"
fingerprint: 8a2157157916e7478a257cda66238f6f17eec626725e95b0dc072e0cb447a5a7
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
