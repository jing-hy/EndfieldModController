---
uid: be59ebad
id: modecontroller.backend.components.assets-runtime.usecases.ports
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产端口", en: "Declare"}
description:
  zh: >
      用例层自己声明的端口形状：候选根、文件、解压落位、探测、压缩包、资产包来源、版本形态、显卡、批量重试、串行锁、时钟。只描述形状，不 import 实现。
      
  en: >
      The port shapes declared by the use cases themselves: roots, files, packing, probes, archives, bundle sources, edition shape, GPU, batch retry, the serial lock, and the clock. Shapes only; no implementation imports.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.501Z"
fingerprint: 94e711d02552513b9dd28d21e2645af7b273b82ce4ebd57523fc71c2ce8e5f76
source:
  - path: "endfieldmodcontroller/usecases/assets/ports.py"
    line: 1
    end_line: 179
apis:
  - protocol: rpc
    path: "components.ports.Roots"
    description:
      zh: >
          Roots
          
      en: >
          Roots
          
---
