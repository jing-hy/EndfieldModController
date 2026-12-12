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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.496Z"
fingerprint: b8408d06c304275f7c062be7df6fb5194b291546857858745d503e6979fb5311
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
