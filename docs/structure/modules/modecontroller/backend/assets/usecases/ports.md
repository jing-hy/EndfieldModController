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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.630Z"
fingerprint: b1461bef15f3fa9b938349d80fd8ae057bdbb204b7fd51ea6f7c9b54dd02bcf1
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
