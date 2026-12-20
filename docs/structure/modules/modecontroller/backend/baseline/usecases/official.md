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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 6f56c5c99530a2972e8952f344a5ed706ad33038898cdaa745f302f0938930ea
source:
  - path: "endfieldmodcontroller/usecases/baseline/official.py"
    line: 1
    end_line: 208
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
