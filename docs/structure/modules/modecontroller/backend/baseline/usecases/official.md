---
uid: 6cf81d46
id: modecontroller.backend.baseline.usecases.official
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "官方清单比对", en: "Official Manifest"}
description:
  zh: >
      官方清单索引、覆盖度、逐文件比对（ok / mismatch / not_covered / official_unknown）、导入。
      
  en: >
      官方清单索引、覆盖度、逐文件比对（ok / mismatch / not_covered / official_unknown）、导入。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.320Z"
fingerprint: 369ba87eafc3e7912847f1205851f20c74ba9d62577be5a21741fea49746cea0
source:
  - path: "endfieldmodcontroller/usecases/baseline/official.py"
apis:
  - protocol: rpc
    path: "baseline.read_official"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.import_official"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.fetch_official"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.usecases.anchors
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.paths
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
