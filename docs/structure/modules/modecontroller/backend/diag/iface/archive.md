---
uid: 8d2779b2
id: modecontroller.backend.diag.iface.archive
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "诊断包归档", en: "Bundle Archive"}
description:
  zh: >
      打开 zip、超限收尾并注明、写文本条目。
      
  en: >
      打开 zip、超限收尾并注明、写文本条目。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.636Z"
fingerprint: 6664613c339ffc5486781580c01bf437dad5ea2770e8eb3cac656ef16fcbd422
source:
  - path: "endfieldmodcontroller/diag/archive.py"
    line: 1
    end_line: 62
apis:
  - protocol: rpc
    path: "open_archive"
    description:
      zh: >
          对外接口 open_archive
          
      en: >
          Public entry open_archive
          
  - protocol: rpc
    path: "safe_write"
    description:
      zh: >
          对外接口 safe_write
          
      en: >
          Public entry safe_write
          
  - protocol: rpc
    path: "diag.archive.write_text"
    description:
      zh: >
          对外接口 write_text
          
      en: >
          Public entry write_text
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
