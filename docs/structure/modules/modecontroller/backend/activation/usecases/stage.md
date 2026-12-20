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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 35d208aaea23256e1d0950f0492dbea48e9c595485b27a540478f4055924f7bb
source:
  - path: "endfieldmodcontroller/usecases/activation/stage.py"
    line: 1
    end_line: 386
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
