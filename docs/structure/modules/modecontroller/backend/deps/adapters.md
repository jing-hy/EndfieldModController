---
uid: 08449c54
id: modecontroller.backend.deps.adapters
parent: modecontroller.backend.deps
tags: [refactor-v2]
name: {zh: "依赖端口实现", en: "Dependency Port Adapters"}
description:
  zh: >
      三个端口的薄转发（零判断）。
      
  en: >
      Thin forwarding for three ports with zero judgement.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.510Z"
fingerprint: b82d4d6aaed5b73a8d6dfd7abb5b4fc156eb3ff390bec99368f6210a383312bb
source:
  - path: "endfieldmodcontroller/adapters/deps_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.adapters.build_ports"
    description:
      zh: >
          组合根：造一组端口实现。
          
      en: >
          Composition root: build one port set.
          
---
