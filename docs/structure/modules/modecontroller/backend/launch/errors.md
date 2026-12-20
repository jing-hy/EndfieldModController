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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 7923b6883b164b11e53c39576d2f39ef24aba6d9c8aee6403edc459682da2e59
source:
  - path: "endfieldmodcontroller/launch/errors.py"
    line: 1
    end_line: 10
  - path: "endfieldmodcontroller/usecases/errors.py"
    line: 1
    end_line: 17
apis:
  - protocol: rpc
    path: "usecases.errors.LaunchError"
    description:
      zh: >
          启动无法继续（要中止并告诉用户原因）。
          
      en: >
          Public entry LaunchError of Launch Errors.
          
---
