---
uid: cfffa248
id: modecontroller.backend.builtin.usecases.catalog
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "组件清单", en: "Component Catalog"}
description:
  zh: >
      组件清单只在这一处（display 名、离线键、目标根归属），“要不要下载 / 自动更新关着就不发网络”的判据也在这。
      
  en: >
      组件清单只在这一处（display 名、离线键、目标根归属），“要不要下载 / 自动更新关着就不发网络”的判据也在这。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.321Z"
fingerprint: 74f52eea83e3597220029d4e8840541c44856e72e04a791c3a8cf503e33cad4e
source:
  - path: "endfieldmodcontroller/usecases/builtin/catalog.py"
apis:
  - protocol: rpc
    path: "builtin.catalog.needs_download"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.catalog.target_root"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
