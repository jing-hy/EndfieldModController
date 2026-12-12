---
uid: be59ebad
id: modecontroller.backend.assets.usecases.ports
parent: modecontroller.backend.assets.usecases
tags: [issue30, assets]
name: {zh: "资产端口", en: "Declare"}
description:
  zh: >
      用例层自己声明的端口形状：候选根、文件、解压落位、探测、压缩包、资产包来源、版本形态、显卡、批量重试、串行锁、时钟。只描述形状，不 import 实现。
      
  en: >
      The port shapes declared by the use cases themselves: roots, files, packing, probes, archives, bundle sources, edition shape, GPU, batch retry, the serial lock, and the clock. Shapes only; no implementation imports.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.658Z"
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
