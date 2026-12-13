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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
fingerprint: 74459f1e9865a2ebfd99bebb61538bbde76006f90a306ed20c19267a60be15d7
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
