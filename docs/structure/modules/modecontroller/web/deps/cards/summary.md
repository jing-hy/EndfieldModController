---
uid: e6998ecc
id: modecontroller.web.deps.cards.summary
parent: modecontroller.web.deps.cards
tags: [frontend]
name: {zh: "摘要三格", en: "Dependency summary"}
description:
  zh: >
      已就位 / 缺失 / 下载中三格读数。
      
  en: >
      Ready, missing and active-download tiles.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.026Z"
fingerprint: 78ca31924776f934a16c5935896137113f959b7836c4ee06a36c0edb569432b0
source:
  - path: "frontend/src/components/deps/DepSummaryTiles.vue"
apis:
  - protocol: rpc
    path: "deps.DepSummaryTiles.ok"
    description:
      zh: >
          组件入参 ok。
          
      en: >
          Component prop ok.
          
  - protocol: rpc
    path: "deps.DepSummaryTiles.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "deps.DepSummaryTiles.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "deps.DepSummaryTiles.missing"
    description:
      zh: >
          组件入参 missing。
          
      en: >
          Component prop missing.
          
deps:
  - kind: event
    to: modecontroller.web.deps.page
    label: {zh: "由页面传属性", en: "Driven by the page"}
---
