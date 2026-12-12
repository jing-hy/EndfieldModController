---
uid: 2d8d7175
id: modecontroller.backend.activation.facade
parent: modecontroller.backend.activation
tags: [activation]
name: {zh: "激活门面", en: "Activation Facade"}
description:
  zh: >
      对外唯一面：把 stage_and_prepare、清理、收编、依赖说明、安全护栏原样 re-export，并注入端口。调用方（接口层、启动、自检）从这里取，不直接碰用例层。
      
  en: >
      对外唯一面：把 stage_and_prepare、清理、收编、依赖说明、安全护栏原样 re-export，并注入端口。调用方（接口层、启动、自检）从这里取，不直接碰用例层。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.477Z"
fingerprint: 248ef984d216fb72be77e98c0d940e9c2cd97d2204f2d5f1497e7b902d063736
source:
  - path: "endfieldmodcontroller/activation.py"
apis:
  - protocol: rpc
    path: "activation.stage_and_prepare"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "activation.LibraryGuardError"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.adapters
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.staging
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases
    label: {zh: "调用", en: "Calls"}
---
