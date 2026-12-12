---
uid: 924d3d9b
id: modecontroller.backend.activation.usecases.stage
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "staging 编排", en: "Staging Orchestration"}
description:
  zh: >
      stage_and_prepare 的唯一顺序：安全闸 → 扫 → 清 → 复制（未变跳过 / 失败重试不打断 / 同角色手动残留跳过）→ 记指纹 → 探针 → 热键 → addon 底座 → 报告。
      
  en: >
      stage_and_prepare 的唯一顺序：安全闸 → 扫 → 清 → 复制（未变跳过 / 失败重试不打断 / 同角色手动残留跳过）→ 记指纹 → 探针 → 热键 → addon 底座 → 报告。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.457Z"
fingerprint: f4c5e7abfae1ff843fb6a6c845684af313515e59fef05de7576a1dab568d1f24
source:
  - path: "endfieldmodcontroller/usecases/activation/stage.py"
apis:
  - protocol: rpc
    path: "activation.stage.orchestrate"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.active-set
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.cleanup
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.defaults
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.fingerprint
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.guard
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.manual
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.models
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
