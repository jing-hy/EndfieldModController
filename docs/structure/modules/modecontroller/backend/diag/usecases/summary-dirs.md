---
uid: 3556b4e0
id: modecontroller.backend.diag.usecases.summary-dirs
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "证据摘要·目录", en: "Dirs Summary"}
description:
  zh: >
      目录清单、同名 addon 重复、DLSS5 目录、目录错位。
      
  en: >
      目录清单、同名 addon 重复、DLSS5 目录、目录错位。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.997Z"
fingerprint: c2bff545a90c8844c8401d21b87c96af8be1290b7f3c9fdfc9806d470b10d1db
source:
  - path: "endfieldmodcontroller/usecases/diag/summary_dirs.py"
    line: 1
    end_line: 130
apis:
  - protocol: rpc
    path: "dir_listing"
    description:
      zh: >
          对外接口 dir_listing
          
      en: >
          Public entry dir_listing
          
  - protocol: rpc
    path: "addon_duplicate_report"
    description:
      zh: >
          对外接口 addon_duplicate_report
          
      en: >
          Public entry addon_duplicate_report
          
  - protocol: rpc
    path: "dlss5_dir_summary"
    description:
      zh: >
          对外接口 dlss5_dir_summary
          
      en: >
          Public entry dlss5_dir_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.postmortem
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.summary-xxmi
    label: {zh: "同层用例", en: "sibling use case"}
---
