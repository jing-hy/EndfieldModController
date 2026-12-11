---
uid: c07d9c02
id: modecontroller.backend.diag.usecases.summary-addon
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "证据摘要·addon", en: "Addon Summary"}
description:
  zh: >
      ReShade add-on 加载结果、面板 addon 日志。
      
  en: >
      ReShade add-on 加载结果、面板 addon 日志。
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.321Z"
fingerprint: 63cd27e3dbc8d3f040f1f75eb2eb3542fee00fb9849de0835f671e2a8efb89f9
source:
  - path: "endfieldmodcontroller/usecases/diag/summary_addon.py"
    line: 1
    end_line: 111
apis:
  - protocol: rpc
    path: "reshade_addon_summary"
    description:
      zh: >
          对外接口 reshade_addon_summary
          
      en: >
          Public entry reshade_addon_summary
          
  - protocol: rpc
    path: "addon_log_summary"
    description:
      zh: >
          对外接口 addon_log_summary
          
      en: >
          Public entry addon_log_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.postmortem
    label: {zh: "同层用例", en: "sibling use case"}
---
