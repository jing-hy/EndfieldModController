---
uid: 6e48f5d7
id: modecontroller.backend.diag.usecases.summary-dlss5
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "证据摘要·DLSS5", en: "DLSS5 Summary"}
description:
  zh: >
      运行库指纹、NR 出帧判据、shader 清单。
      
  en: >
      运行库指纹、NR 出帧判据、shader 清单。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.491Z"
fingerprint: c0e6facb648c602ff2754bd384d743a9ea2153925a8361a961bc406f8d2ab111
source:
  - path: "endfieldmodcontroller/usecases/diag/summary_dlss5.py"
    line: 1
    end_line: 162
apis:
  - protocol: rpc
    path: "nvngx_fingerprint"
    description:
      zh: >
          对外接口 nvngx_fingerprint
          
      en: >
          Public entry nvngx_fingerprint
          
  - protocol: rpc
    path: "nr_frames_summary"
    description:
      zh: >
          对外接口 nr_frames_summary
          
      en: >
          Public entry nr_frames_summary
          
  - protocol: rpc
    path: "shader_summary"
    description:
      zh: >
          对外接口 shader_summary
          
      en: >
          Public entry shader_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
