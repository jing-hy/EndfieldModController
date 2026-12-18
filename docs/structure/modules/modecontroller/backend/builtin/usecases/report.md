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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.751Z"
fingerprint: 7edf0be77468a92425455f9b070e9c41e5e1b0177ad60492845c6eac0f555cf9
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
