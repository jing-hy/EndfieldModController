---
uid: 90a44806
id: modecontroller.backend.selfcheck.iface.runtime
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "运行库版本", en: "Runtime Versions"}
description:
  zh: >
      读注册表里的 VC++ 版本与版本比较。
      
  en: >
      读注册表里的 VC++ 版本与版本比较。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.975Z"
fingerprint: 6361ef51c444a74d7a785cdd386d1892cd96bcbcc170922c177c72e9c58835da
source:
  - path: "endfieldmodcontroller/selfcheck/runtime.py"
    line: 1
    end_line: 50
apis:
  - protocol: rpc
    path: "selfcheck.runtime.versiontuple"
    description:
      zh: >
          对外接口 version_tuple
          
      en: >
          Public entry version_tuple
          
  - protocol: rpc
    path: "selfcheck.runtime.vcruntimeversions"
    description:
      zh: >
          对外接口 vc_runtime_versions
          
      en: >
          Public entry vc_runtime_versions
          
  - protocol: rpc
    path: "selfcheck.runtime.nowstamp"
    description:
      zh: >
          对外接口 now_stamp
          
      en: >
          Public entry now_stamp
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
