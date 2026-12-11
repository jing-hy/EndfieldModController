---
uid: 584b8964
id: modecontroller.backend.api.usecases.imports
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "导入会话", en: "Import Sessions"}
description:
  zh: >
      分段导入的去重与入库判定。
      
  en: >
      分段导入的去重与入库判定。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.475Z"
fingerprint: 43c2c66c250090c70bccb842986aa4b1bd92345cafc87af29c78c01608a87329
source:
  - path: "endfieldmodcontroller/usecases/session/imports.py"
    line: 1
    end_line: 193
apis:
  - protocol: rpc
    path: "session.imports.session_expired"
    description:
      zh: >
          对外接口 session_expired
          
      en: >
          Public entry session_expired
          
  - protocol: rpc
    path: "session.imports.begin_record"
    description:
      zh: >
          对外接口 begin_record
          
      en: >
          Public entry begin_record
          
  - protocol: rpc
    path: "session.imports.begin_payload"
    description:
      zh: >
          对外接口 begin_payload
          
      en: >
          Public entry begin_payload
          
---
