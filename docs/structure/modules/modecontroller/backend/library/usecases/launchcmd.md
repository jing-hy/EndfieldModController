---
uid: 17d930e4
id: modecontroller.backend.library.usecases.launchcmd
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "启动命令与环境", en: "Launch Command and Env"}
description:
  zh: >
      XXMI 启动命令与 ReShade 环境变量。
      
  en: >
      XXMI 启动命令与 ReShade 环境变量。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.719Z"
fingerprint: f477d883c3c010b6c141b10c49c6964ef25677b35cfae17eca1bc160772cec16
source:
  - path: "endfieldmodcontroller/usecases/library/launchcmd.py"
    line: 1
    end_line: 49
apis:
  - protocol: rpc
    path: "build_xxmi_launch_command"
    description:
      zh: >
          对外接口 build_xxmi_launch_command
          
      en: >
          Public entry build_xxmi_launch_command
          
  - protocol: rpc
    path: "build_reshade_launch_env"
    description:
      zh: >
          对外接口 build_reshade_launch_env
          
      en: >
          Public entry build_reshade_launch_env
          
deps:
  - kind: call
    to: modecontroller.backend.library.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
