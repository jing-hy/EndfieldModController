---
uid: b200001e
id: modecontroller.web.bridge.fixtures
parent: modecontroller.web.bridge
tags: [bridge]
name: {zh: "模拟夹具", en: "Mock Fixtures"}
description:
  zh: >
      覆盖列表/空库/角色墙/大库/故障五种场景。
      
  en: >
      Fixtures for five scenarios.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.975Z"
fingerprint: cd1e86e605af4d3fef4cd128724dacc1b04f7f6a7b66c340d7953ef7d31cdbec
source:
  - path: "frontend/src/lib/bridge/fixtures.ts"
apis:
  - protocol: rpc
    path: "bridge.fixtures.demoState"
    description:
      zh: >
          demoState 的对外入口。
          
      en: >
          Public entry demoState of Mock Fixtures.
          
  - protocol: rpc
    path: "bridge.fixtures.demoGallery"
    description:
      zh: >
          demoGallery 的对外入口。
          
      en: >
          Public entry demoGallery of Mock Fixtures.
          
  - protocol: rpc
    path: "bridge.fixtures.demoConflicts"
    description:
      zh: >
          demoConflicts 的对外入口。
          
      en: >
          Public entry demoConflicts of Mock Fixtures.
          
  - protocol: rpc
    path: "bridge.fixtures.demoScenario"
    description:
      zh: >
          demoScenario 的对外入口。
          
      en: >
          Public entry demoScenario of Mock Fixtures.
          
  - protocol: rpc
    path: "bridge.fixtures.scenarioFromUrl"
    description:
      zh: >
          scenarioFromUrl 的对外入口。
          
      en: >
          Public entry scenarioFromUrl of Mock Fixtures.
          
---
