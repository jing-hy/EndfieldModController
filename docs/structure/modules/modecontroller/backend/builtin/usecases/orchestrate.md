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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.619Z"
fingerprint: 7f237acb3452f06ed00bdb2b0acfdef89cf37a515a1df671c08ad8a1459d3b8e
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
