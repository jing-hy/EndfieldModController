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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 8259747d076fd246e476c0d1f80d8d0c975404a52fe5b904c66160eac430de7b
source:
  - path: "endfieldmodcontroller/usecases/dlss5/ports.py"
    line: 1
    end_line: 123
apis:
  - protocol: rpc
    path: "dlss5.ports.Files"
    description:
      zh: >
          Files
          
      en: >
          Files
          
---
