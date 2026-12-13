---
uid: b1c0b008
id: modecontroller.backend.bundle
parent: modecontroller.backend
tags: [bundle, upstream]
name: {zh: "随包组件与上游查询", en: "Bundled Components & Upstream Queries"}
description:
  zh: >
      把随程序发布的组件与「从上游取」的能力集中在一处：随包组件版本表、离线依赖包、RabbitFX 随包、以及 GitHub 发布/资产查询原语（多个领域共用）。资产运行库另立「资产运行库」域。
      
  en: >
      Everything shipped with the app or fetched from upstream: the bundled component version table, the offline dependency bundle, bundled RabbitFX, and the shared GitHub release/asset query primitive. The runtime-asset subsystem lives in its own domain.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.918Z"
fingerprint: 58c51e8bff65ce827999b10a831d1acd9a8056c7af2987943c0fc23caed9d653
source:
  - path: "endfieldmodcontroller/dependencies.py"
    line: 1
    end_line: 144
  - path: "endfieldmodcontroller/runtime_deps.py"
    line: 1
    end_line: 188
  - path: "endfieldmodcontroller/runtime_assets.py"
    line: 1
    end_line: 353
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.bundle.offline-deps
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.bundle.github
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.deps.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.expand
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.dlss5-runtime
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.baseline
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.download
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.builtin.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.selfcheck.usecases.mods
    label: {zh: "导入并使用", en: "Imports and uses"}
---
