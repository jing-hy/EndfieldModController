---
uid: e3241bd3
id: modecontroller.backend.selfcheck.iface.pe
parent: modecontroller.backend.selfcheck.iface
tags: [selfcheck]
name: {zh: "PE 探测", en: "PE Probe"}
description:
  zh: >
      PE 导入表里有没有某个 DLL 名。
      
  en: >
      PE 导入表里有没有某个 DLL 名。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.728Z"
fingerprint: 60ccb6bf78c580044cf9fa5f6a28454e1e789f58903d2be39a32c7c62e921a09
source:
  - path: "endfieldmodcontroller/selfcheck/pe.py"
    line: 1
    end_line: 104
apis:
  - protocol: rpc
    path: "selfcheck.pe.importsnamebytes"
    description:
      zh: >
          对外接口 imports_name_bytes
          
      en: >
          Public entry imports_name_bytes
          
  - protocol: rpc
    path: "selfcheck.pe.importsname"
    description:
      zh: >
          对外接口 imports_name
          
      en: >
          Public entry imports_name
          
---
