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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.674Z"
fingerprint: dca9b778a25b8dff18aa591e5fc0a37830ba12083f5e1b3bfce48734140ce85b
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
