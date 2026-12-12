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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.643Z"
fingerprint: 42250d8f883bfdbc25378f757a30bb76365a587fdf77ce8e8849e98be8980b7a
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
