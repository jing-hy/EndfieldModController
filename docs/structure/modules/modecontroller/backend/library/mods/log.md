---
uid: 6ecb4fad
id: modecontroller.backend.library.mods.log
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "日志出口", en: "Log Sink"}
description:
  zh: >
      把领域层的 note/warn 转成一次日志调用。
      
  en: >
      把领域层的 note/warn 转成一次日志调用。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.506Z"
fingerprint: 7e67f7730306ec6c853bf157e7f222d2c1127f015d42f844f6383bc958155cbd
source:
  - path: "endfieldmodcontroller/mods/log.py"
    line: 1
    end_line: 22
apis:
  - protocol: rpc
    path: "library.log.note"
    description:
      zh: >
          对外接口 note
          
      en: >
          Public entry note
          
  - protocol: rpc
    path: "library.log.warn"
    description:
      zh: >
          对外接口 warn
          
      en: >
          Public entry warn
          
---
