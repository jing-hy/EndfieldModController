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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.646Z"
fingerprint: 90911674742aa0ce627a943ecfe0824e2703dd263790a3107d964620ee0e3bd1
source:
  - path: "endfieldmodcontroller/usecases/builtin/orchestrate.py"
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
