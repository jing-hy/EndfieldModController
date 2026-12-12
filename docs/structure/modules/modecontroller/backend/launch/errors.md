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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:00.200Z"
fingerprint: af5f4a80433230ff7bebb94a3ed674fde2f9ecec610cb7fa991d84c14b7433b9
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
