---
uid: aad6c8df
id: modecontroller.backend.sbm.adapters
parent: modecontroller.backend.sbm
tags: [refactor-v2]
name: {zh: "乳摇端口实现", en: "SBm Port Adapters"}
description:
  zh: >
      九个端口的薄转发（零判断）；线程与睡眠只在这里。
      
  en: >
      Thin forwarding for nine ports with zero judgement; threading and sleeps live only here.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.554Z"
fingerprint: c7a6511a528510c8a24d303af739283c464fae146f25e72c254d6f4776dfb1a6
source:
  - path: "endfieldmodcontroller/adapters/sbm_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.adapters.build_ports"
    description:
      zh: >
          组合根：造一组端口实现。
          
      en: >
          Composition root: build one port set.
          
  - protocol: rpc
    path: "sbm.adapters.build_ports_with_hooks"
    description:
      zh: >
          门面组合根：两个打桩点接进端口。
          
      en: >
          Facade composition root wiring the two stub points.
          
---
