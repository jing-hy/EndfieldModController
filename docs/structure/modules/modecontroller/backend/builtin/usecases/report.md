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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 2ff6f94d28646fb0e25dda9b7379b2c14babfb2b3dc9225685eb55a5a252f59c
source:
  - path: "endfieldmodcontroller/usecases/builtin/report.py"
    line: 1
    end_line: 155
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
