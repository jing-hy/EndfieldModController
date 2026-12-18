---
uid: 1f5de72e
id: modecontroller.backend.eff.adapters
parent: modecontroller.backend.eff
tags: [eff-integration]
name: {zh: "EFF 端口实现", en: "EFF Port Adapters"}
description:
  zh: >
      实现 EFF 领域端口协议（文件、路径、包来源与日志）。
      
  en: >
      Implements EFF domain ports for files, layout, pack source, and observe.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.280Z"
fingerprint: fc1e6bbe9e3e1c7bc084a7a10cda6f78255cd1cf67135dd1063b82a2d1bf2bcf
source:
  - path: "endfieldmodcontroller/adapters/eff_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.adapters.build_ports"
    description:
      zh: >
          构造 EFF 端口容器
          
      en: >
          Build EFF ports container
          
---
