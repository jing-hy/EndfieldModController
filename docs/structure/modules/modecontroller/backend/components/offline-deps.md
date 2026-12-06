---
uid: 636fd1ee
id: modecontroller.backend.components.offline-deps
parent: modecontroller.backend.components
name: {zh: "离线依赖包", en: "Offline Dependency Bundle"}
description:
  zh: >
      给连不上 GitHub 的机器导入 deps-bundle.zip：校验清单 sha256、按需解出组件并写回索引，实现离线自动配置。
      
  en: >
      Imports deps-bundle.zip on machines without GitHub access: verifies manifest sha256, extracts components on demand and writes the index back.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.223Z"
fingerprint: 25518a79232f35201ed4766962b63e0db3ef5394527f9bacec8e2f2d978c80e9
source:
  - path: "endfieldmodcontroller/offline_deps.py"
    line: 1
    end_line: 340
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
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
