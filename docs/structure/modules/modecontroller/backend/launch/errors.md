---
uid: bf7eb0da
id: modecontroller.backend.launch.errors
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "启动异常", en: "Launch Errors"}
description:
  zh: >
      启动链路自己的异常类型。
      
  en: >
      Exception type for the launch pipeline.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.749Z"
fingerprint: 3ce349e26da197e14dfb59efc4979e9cc228676b201aa0764252afcaf08372cb
source:
  - path: "endfieldmodcontroller/launch/errors.py"
    line: 1
    end_line: 7
  - path: "endfieldmodcontroller/usecases/errors.py"
    line: 1
    end_line: 9
apis:
  - protocol: rpc
    path: "usecases.errors.LaunchError"
    description:
      zh: >
          启动无法继续（要中止并告诉用户原因）。
          
      en: >
          Public entry LaunchError of Launch Errors.
          
---
