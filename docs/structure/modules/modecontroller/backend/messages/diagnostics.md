---
uid: f6a7b8c9
id: modecontroller.backend.messages.diagnostics
parent: modecontroller.backend.messages
tags: [backend, copy]
name: {zh: "诊断与崩溃文案", en: "Diagnostics and crash copy"}
description:
  zh: >
      诊断包、崩溃判定与取证、自检的提示文案。
      
  en: >
      Copy for diagnostics bundles, crash triage and self-check.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:05.755Z"
fingerprint: fdec14a8b5c16d3f8ddb26d4ad8f4d4e71b4c5389c04db6f09f3e10217b6f57f
source:
  - path: "endfieldmodcontroller/messages/diagnostics.py"
apis:
  - protocol: file
    path: "diagnostics"
    description:
      zh: >
          纯数据/配置：诊断与崩溃文案；没有可调用入口，值直接从这里取。
      en: >
          Pure data or configuration (Diagnostics and crash copy); nothing callable, values are read directly.
---
