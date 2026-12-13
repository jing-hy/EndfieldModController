---
uid: b200001d
id: modecontroller.web.bridge.mock
parent: modecontroller.web.bridge
tags: [bridge]
name: {zh: "模拟端口", en: "Mock Port"}
description:
  zh: >
      夹具驱动的实现，供开发、截图与用例。
      
  en: >
      Fixture-driven implementation.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.024Z"
fingerprint: ce68998e72fb83a7a5751759b1cb386a3f1f668d1da79093559a45b3103efe82
source:
  - path: "frontend/src/lib/bridge/mock.ts"
apis:
  - protocol: rpc
    path: "bridge.mock.createMockPort"
    description:
      zh: >
          createMockPort 的对外入口。
          
      en: >
          Public entry createMockPort of Mock Port.
          
---
