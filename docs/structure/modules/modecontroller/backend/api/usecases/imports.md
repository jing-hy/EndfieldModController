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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.903Z"
fingerprint: 7633147139da13cc4d65cff433bad85a88f177d88bf3db9ff12c52110bef0b78
source:
  - path: "endfieldmodcontroller/usecases/session/imports.py"
    line: 1
    end_line: 187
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
