---
uid: 7d7a9168
id: modecontroller.web.launch.cards.tools
parent: modecontroller.web.launch.cards
tags: [frontend]
name: {zh: "诊断工具卡", en: "Launch tools card"}
description:
  zh: >
      四个次操作 + 渲染 API 警告标签。
      
  en: >
      Four secondary actions and render API notice.
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.399Z"
fingerprint: a41d491e71293e2042d2edc29264335e84a26817aa7414aff301c933d27f3c6d
source:
  - path: "frontend/src/components/launch/LaunchToolsCard.vue"
apis:
  - protocol: rpc
    path: "launch.LaunchToolsCard.notice"
    description:
      zh: >
          组件入参 notice。
          
      en: >
          Component prop notice.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.tone"
    description:
      zh: >
          组件入参 tone。
          
      en: >
          Component prop tone.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.run"
    description:
      zh: >
          组件事件 run。
          
      en: >
          Component event run.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.integrity"
    description:
      zh: >
          组件事件 integrity。
          
      en: >
          Component event integrity.
          
deps:
  - kind: event
    to: modecontroller.web.launch.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
