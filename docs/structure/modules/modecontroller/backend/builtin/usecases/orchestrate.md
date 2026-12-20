---
uid: 49e9d0ab
id: modecontroller.backend.builtin.usecases.orchestrate
parent: modecontroller.backend.builtin.usecases
tags: [builtin]
name: {zh: "总编排", en: "Orchestration"}
description:
  zh: >
      `ensure_all` 的唯一顺序 + 重试 + 状态归一（有更新 / 待安装不算失败，否则会被重试三次）。
      
  en: >
      `ensure_all` 的唯一顺序 + 重试 + 状态归一（有更新 / 待安装不算失败，否则会被重试三次）。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 4a688f9f544bebef3541122d836cfcba7909e514d74dfc88424917dace95183b
source:
  - path: "endfieldmodcontroller/usecases/builtin/orchestrate.py"
    line: 1
    end_line: 105
apis:
  - protocol: rpc
    path: "builtin.ensure_all"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.usecases.catalog
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.install
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.report
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.streamline
    label: {zh: "调用", en: "Calls"}
---
