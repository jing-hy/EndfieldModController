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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.829Z"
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
