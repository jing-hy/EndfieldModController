---
uid: c5e9037b
id: modecontroller.backend.launch.adapters
parent: modecontroller.backend.launch
tags: [launch, adapters]
name: {zh: "启动端口实现（接口）", en: "Launch Port Adapters (Interface)"}
description:
  zh: >
      把 ports 声明的每个方法薄转发到既有实现：进程/拉起走 launch.procs、spawn、state，文件侧走 activation 与 launch.reshade_runtime，第三方走 importers、integrity、runtime_deps、game_original、pso_cache、game_clean、efmi_jiggle。零判断。
      
  en: >
      Thin forwarders implementing every declared port method onto existing modules; no business decisions.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.753Z"
fingerprint: 1bf6adb1fae684cb16d79de8c58f93f87455f20a18ef52fc937b74332b78e228
source:
  - path: "endfieldmodcontroller/adapters/launch_ports.py"
    line: 1
    end_line: 331
apis:
  - protocol: rpc
    path: "launch.adapters.LaunchPorts"
    description:
      zh: >
          LaunchPorts
          
      en: >
          LaunchPorts
          
deps:
  - kind: call
    to: modecontroller.backend.config.usecases.staging
    label: {zh: "对齐中转目录（判据唯一）", en: "Aligns staging (single rule)"}
  - kind: call
    to: modecontroller.backend.config.adapters
    label: {zh: "取配置端口", en: "Gets config ports"}
---

薄包装层：每个方法只做转发与形状适配，任何「要不要做」的判断都在用例层。
