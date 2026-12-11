---
uid: fe0cbe82
id: modecontroller.backend.diag.usecases.clocks
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "时间排版", en: "Clock and Stamps"}
description:
  zh: >
      日志行/文件名/给人看的时间戳。
      
  en: >
      日志行/文件名/给人看的时间戳。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.702Z"
fingerprint: 0ff0fd01e58476c3c9bdc340e8599f65737c69777829c159bc5ace0d3d246c57
source:
  - path: "endfieldmodcontroller/usecases/diag/clocks.py"
    line: 1
    end_line: 41
apis:
  - protocol: rpc
    path: "line_stamp"
    description:
      zh: >
          对外接口 line_stamp
          
      en: >
          Public entry line_stamp
          
  - protocol: rpc
    path: "file_stamp"
    description:
      zh: >
          对外接口 file_stamp
          
      en: >
          Public entry file_stamp
          
  - protocol: rpc
    path: "day"
    description:
      zh: >
          对外接口 day
          
      en: >
          Public entry day
          
---
