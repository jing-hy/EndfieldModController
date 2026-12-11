---
uid: 0b256974
id: modecontroller.backend.observe.crash-facade
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃取证门面：调用方与测试按 crashwatch.X 取用。", en: "Crash Facade"}
description:
  zh: >
      崩溃取证门面：调用方与测试按 crashwatch.X 取用。
      
  en: >
      Compatibility surface plus composition root: orchestration wrappers inject ports, everything else re-exports the same objects.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.364Z"
fingerprint: d6095ed3759cecf956e8c29a1cb9e56772a53cc4848390bb629f7aaa24592cf9
source:
  - path: "endfieldmodcontroller/crashwatch.py"
    line: 1
    end_line: 523
apis: []
deps:
  - kind: call
    to: modecontroller.backend.observe.crash-adapters
    label: {zh: "组合根注入端口", en: "组合根注入端口"}
  - kind: call
    to: modecontroller.backend.observe.watch
    label: {zh: "转发监视入口", en: "转发监视入口"}
---
