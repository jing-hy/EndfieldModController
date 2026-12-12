---
uid: c7a1d012
id: modecontroller.backend.gameclean.usecases.models
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "审计的数据模型", en: "Audit Data Model"}
description:
  zh: >
      一条「原版不会有」的发现：分类、相对路径、绝对路径、大小、sha256、说明。它是审计与净化之间唯一的交接物，也是清单里条目的形状（旧备份清单必须能原样读回）。
      
  en: >
      One finding: category, relative path, absolute path, size, sha256, detail. It is the only hand-off between audit and purge, and the shape of manifest entries (old manifests must still load).
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.742Z"
fingerprint: 3d857684119a0c2fb5ebbb122260949a3e03531f5c4f744796acadf68f918b71
source:
  - path: "endfieldmodcontroller/usecases/gameclean/models.py"
    line: 1
    end_line: 49
apis:
  - protocol: rpc
    path: "game_clean.Finding"
    description:
      zh: >
          一条发现：分类、路径、大小、sha256，以及它是不是被认成 ReShade 载荷。
          
      en: >
          One finding: category, path, size, sha256 and whether it is recognised as a ReShade payload.
          
deps:
  - kind: reference
    to: modecontroller.backend.gameclean.interface.constants
    label: {zh: "分类标签", en: "Category labels"}
---
