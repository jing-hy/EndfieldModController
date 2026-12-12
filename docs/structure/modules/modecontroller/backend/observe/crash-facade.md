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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.786Z"
fingerprint: d6095ed3759cecf956e8c29a1cb9e56772a53cc4848390bb629f7aaa24592cf9
source:
  - path: "endfieldmodcontroller/crashwatch.py"
    line: 1
    end_line: 523
apis:
  - protocol: rpc
    path: "crashwatch.crash_advice"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry crash_advice of Crash Facade.
          
  - protocol: rpc
    path: "crashwatch.fault_modules"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry fault_modules of Crash Facade.
          
  - protocol: rpc
    path: "crashwatch.latest_bundle"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry latest_bundle of Crash Facade.
          
  - protocol: rpc
    path: "crashwatch.make_bundle"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry make_bundle of Crash Facade.
          
  - protocol: rpc
    path: "crashwatch.classify_cause"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry classify_cause of Crash Facade.
          
  - protocol: rpc
    path: "crashwatch.collect_evidence"
    description:
      zh: >
          组合根：注入端口后交给用例层（顺序不在这里）。
          
      en: >
          Public entry collect_evidence of Crash Facade.
          
deps:
  - kind: call
    to: modecontroller.backend.observe.crash-adapters
    label: {zh: "组合根注入端口", en: "组合根注入端口"}
  - kind: call
    to: modecontroller.backend.observe.watch
    label: {zh: "转发监视入口", en: "转发监视入口"}
---
