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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.926Z"
fingerprint: 9dcf795eb1f07214f3539d03902164201ddd15aa341e69292a694450234845bd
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
