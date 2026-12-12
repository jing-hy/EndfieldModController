---
uid: 6105adbc
id: modecontroller.backend.diag.iface.candidates
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "候选落点扫描", en: "Candidate Discovery"}
description:
  zh: >
      Player.log / Unity 崩溃 / WER / dump / ReShade / EFMI / addon 日志的落点扫描。
      
  en: >
      Player.log / Unity 崩溃 / WER / dump / ReShade / EFMI / addon 日志的落点扫描。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.515Z"
fingerprint: ad0540e9aadcd0670e0cbf5c1e9f60b3590c9de2e78559f176ab4952d004c3b3
source:
  - path: "endfieldmodcontroller/diag/candidates.py"
    line: 1
    end_line: 378
apis:
  - protocol: rpc
    path: "reshade_log_candidates"
    description:
      zh: >
          对外接口 reshade_log_candidates
          
      en: >
          Public entry reshade_log_candidates
          
  - protocol: rpc
    path: "efmi_probe_paths"
    description:
      zh: >
          对外接口 efmi_probe_paths
          
      en: >
          Public entry efmi_probe_paths
          
  - protocol: rpc
    path: "efmi_log_candidates"
    description:
      zh: >
          对外接口 efmi_log_candidates
          
      en: >
          Public entry efmi_log_candidates
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
  - kind: call
    to: modecontroller.backend.diag.iface.file-facts
    label: {zh: "同层原语", en: "sibling primitive"}
  - kind: call
    to: modecontroller.backend.diag.iface.paths
    label: {zh: "同层原语", en: "sibling primitive"}
---
