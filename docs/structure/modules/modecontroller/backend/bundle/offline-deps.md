---
uid: 636fd1ee
id: modecontroller.backend.bundle.offline-deps
parent: modecontroller.backend.bundle
name: {zh: "离线依赖包", en: "Offline Dependency Bundle"}
description:
  zh: >
      给连不上 GitHub 的机器导入 deps-bundle.zip：校验清单 sha256、按需解出组件并写回索引，实现离线自动配置。
      
  en: >
      Imports deps-bundle.zip on machines without GitHub access: verifies manifest sha256, extracts components on demand and writes the index back.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 3054bd718f0bc8207a659f426c14cb2d184affcd52488a2054db3aa6cb6c46bc
source:
  - path: "endfieldmodcontroller/offline_deps.py"
    line: 1
    end_line: 371
apis:
  - protocol: rpc
    path: "is_deps_bundle"
    description:
      zh: >
          是不是离线依赖包
          
      en: >
          Whether a file is a deps bundle
          
  - protocol: rpc
    path: "inspect_deps_bundle"
    description:
      zh: >
          检查离线包内容
          
      en: >
          Inspect a bundle
          
  - protocol: rpc
    path: "import_deps_bundle"
    description:
      zh: >
          导入并配置离线包
          
      en: >
          Import and configure a bundle
          
  - protocol: rpc
    path: "load_index"
    description:
      zh: >
          读取离线索引
          
      en: >
          Load the offline index
          
  - protocol: rpc
    path: "find_asset"
    description:
      zh: >
          按名字找离线资产
          
      en: >
          Find a bundled asset
          
  - protocol: rpc
    path: "resolve_offline"
    description:
      zh: >
          离线解析某个组件
          
      en: >
          Resolve a component offline
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
