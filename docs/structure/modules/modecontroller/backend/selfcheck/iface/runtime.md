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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.371Z"
fingerprint: adf0e7ba44bd60aa09f6aff9a678a1472855aec6d18a45b5d089bbd26b94e581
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
