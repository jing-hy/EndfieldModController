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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.764Z"
fingerprint: eff420716ac287365c2c8fbc03768d393d52bada31b0418ce0c171e48eb8d1a4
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
