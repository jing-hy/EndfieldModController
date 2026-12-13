---
uid: d1a50107
id: modecontroller.backend.dlss5.usecases.ports
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "组件端口", en: "Component Ports"}
description:
  zh: >
      领域声明、接口实现、组合根注入的七个端口：文件、压缩包、上游、取源、运行库、版本形态、批量重试。
      
  en: >
      Seven ports declared by the domain, implemented by the interface layer, injected at the composition root: files, archives, upstream, sources, runtime, edition, batches.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.937Z"
fingerprint: 32af1a8da7b7d5227ff2c067190fe5c1f36735b9ce54b2e967c2928def9edc93
source:
  - path: "endfieldmodcontroller/usecases/dlss5/ports.py"
    line: 1
    end_line: 120
apis:
  - protocol: rpc
    path: "dlss5.ports.Files"
    description:
      zh: >
          Files
          
      en: >
          Files
          
---
