---
uid: 9888dd0a
id: modecontroller.backend.diag.iface.reveal
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "打开方式", en: "Reveal"}
description:
  zh: >
      资源管理器定位与兜底打开。
      
  en: >
      资源管理器定位与兜底打开。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.333Z"
fingerprint: a9a94938bef0d559bc582f75fbd05940588626306abdcfdf27923261efda4d31
source:
  - path: "endfieldmodcontroller/diag/reveal.py"
    line: 1
    end_line: 58
apis:
  - protocol: rpc
    path: "normalize_open_target"
    description:
      zh: >
          对外接口 normalize_open_target
          
      en: >
          Public entry normalize_open_target
          
  - protocol: rpc
    path: "creation_flags"
    description:
      zh: >
          对外接口 creation_flags
          
      en: >
          Public entry creation_flags
          
  - protocol: rpc
    path: "reveal_target"
    description:
      zh: >
          对外接口 reveal_target
          
      en: >
          Public entry reveal_target
          
---
