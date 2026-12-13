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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.970Z"
fingerprint: c468667e16662ab17783f0f84261eeb00ef83696bfb25398f053b46bcd1a94ad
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
