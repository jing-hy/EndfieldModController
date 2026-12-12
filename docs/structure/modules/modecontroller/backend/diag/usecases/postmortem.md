---
uid: bec591d0
id: modecontroller.backend.diag.usecases.postmortem
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "退出后取证", en: "Postmortem"}
description:
  zh: >
      正常退出不打包、异常退出才取证并出包。
      
  en: >
      正常退出不打包、异常退出才取证并出包。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.519Z"
fingerprint: d84894a20a7e4d93970b31eb186092677d945479a5e22ac65367d3bad03ed3f7
source:
  - path: "endfieldmodcontroller/usecases/diag/postmortem.py"
    line: 1
    end_line: 169
apis:
  - protocol: rpc
    path: "try_capture"
    description:
      zh: >
          对外接口 try_capture
          
      en: >
          Public entry try_capture
          
  - protocol: rpc
    path: "record_trace_phase"
    description:
      zh: >
          对外接口 record_trace_phase
          
      en: >
          Public entry record_trace_phase
          
  - protocol: rpc
    path: "capture_postmortem"
    description:
      zh: >
          对外接口 capture_postmortem
          
      en: >
          Public entry capture_postmortem
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.collect
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.exit-codes
    label: {zh: "同层用例", en: "sibling use case"}
---
