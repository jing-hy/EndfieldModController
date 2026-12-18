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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.645Z"
fingerprint: af24c4ffbf38bf61aff54861ea21f2a8d3707253dad011a673134e4c845c84f4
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
