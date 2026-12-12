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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.492Z"
fingerprint: 8fc9f589ba87e2f3eb5b15bc434291e0c3c4e9f139bf2daef9342bc70948a0eb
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
