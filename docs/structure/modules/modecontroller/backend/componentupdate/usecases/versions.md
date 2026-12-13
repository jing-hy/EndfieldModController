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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.921Z"
fingerprint: d1dadb276110509d067da7e676267b16474ae75529265b746232382905c65f30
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
