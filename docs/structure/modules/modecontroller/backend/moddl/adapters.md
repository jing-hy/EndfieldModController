---
uid: "296242e6"
id: modecontroller.backend.moddl.adapters
parent: modecontroller.backend.moddl
state: planned
tags: [refactor-v2]
name: {zh: "下载端口实现", en: "Download Port Adapters"}
description:
  zh: >
      七个端口的薄转发（零判断）。
      
  en: >
      Thin forwarding for seven ports with zero judgement.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/adapters/moddl_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.adapters.build_ports"
    description:
      zh: >
          组合根：造一组端口实现。
          
      en: >
          Composition root: build one port set.
          
---
