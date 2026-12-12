---
uid: b4f98d27
id: modecontroller.backend.builtin.usecases.report
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "依赖页报告", en: "Component Report"}
description:
  zh: >
      逐组件的内置报告、预演结果、VC++ 单条结论（它不走重试那套，只报“要不要装”）。
      
  en: >
      逐组件的内置报告、预演结果、VC++ 单条结论（它不走重试那套，只报“要不要装”）。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.619Z"
fingerprint: 5ff12b1f1a9ec8341a538044295bc3790db551aaa418bb13a0c7af7f58fee7db
source:
  - path: "endfieldmodcontroller/usecases/builtin/report.py"
apis:
  - protocol: rpc
    path: "builtin.builtin_report"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "builtin.dry_run_results"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.usecases.catalog
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
