---
uid: "296242e6"
id: modecontroller.backend.moddl.adapters
parent: modecontroller.backend.moddl
tags: [refactor-v2]
name: {zh: "下载端口实现", en: "Download Port Adapters"}
description:
  zh: >
      七个端口的薄转发（零判断）。
      
  en: >
      Thin forwarding for seven ports with zero judgement.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.954Z"
fingerprint: baaf3235fc3be43670d635f6633a53973d437c73420c9a8dace083b6f6ed06f8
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
