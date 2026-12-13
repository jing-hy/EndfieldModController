---
uid: cb11ce77
id: modecontroller.backend.launch.sequence
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "启动序列", en: "Launch Sequence"}
description:
  zh: >
      启动序列本体：环境、命令行、预览与真实启动、官方 GUI。
      
  en: >
      The launch sequence itself.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.948Z"
fingerprint: 2d8d106a71e5ab86a93d9b682a3b87750ca8516fb9e49390b10631184168e244
source:
  - path: "endfieldmodcontroller/launch/sequence.py"
    line: 1
    end_line: 46
apis:
  - protocol: rpc
    path: "launch.sequence.build_launch_env"
    description:
      zh: >
          把当前环境快照交给纯函数算启动环境（`os.environ` 的读取在端口里）。
          
      en: >
          Public entry build_launch_env of Launch Sequence.
          
  - protocol: rpc
    path: "launch.sequence.build_launch_command"
    description:
      zh: >
          build_launch_command 的对外入口。
          
      en: >
          Public entry build_launch_command of Launch Sequence.
          
  - protocol: rpc
    path: "launch.sequence.launch_official_gui"
    description:
      zh: >
          launch_official_gui 的对外入口。
          
      en: >
          Public entry launch_official_gui of Launch Sequence.
          
  - protocol: rpc
    path: "launch.sequence.install_missing_dependencies"
    description:
      zh: >
          install_missing_dependencies 的对外入口。
          
      en: >
          Public entry install_missing_dependencies of Launch Sequence.
          
  - protocol: rpc
    path: "launch.sequence.launch"
    description:
      zh: >
          launch 的对外入口。
          
      en: >
          Public entry launch of Launch Sequence.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.adapters
    label: {zh: "组合根注入端口实现", en: "Injects port adapters"}
  - kind: call
    to: modecontroller.backend.launch.bootstrap
    label: {zh: "转调用例层", en: "Calls the use case"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "启动参数类型", en: "Launch argument types"}
---
