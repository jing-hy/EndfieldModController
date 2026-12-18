---
uid: d1a5010b
id: modecontroller.backend.dlss5.usecases.versions
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "检查更新", en: "Update Check"}
description:
  zh: >
      取上游 → 与已装比 → 出报告；报告字段是更新页契约，不许顺手改。
      
  en: >
      Fetch upstream, compare with what is installed, emit the report whose fields are the update page contract.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.709Z"
fingerprint: 7826ce90a633033c61a63a18acab265bc0bb6616cbb4f76ecbbe467ba7e4d1cc
source:
  - path: "endfieldmodcontroller/usecases/dlss5/versions.py"
    line: 1
    end_line: 66
apis:
  - protocol: rpc
    path: "check_updates"
    description:
      zh: >
          把已装版本与上游比，说出哪些能更新。
          
      en: >
          Compares installed versions against upstream and says what can update.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases.plan
    label: {zh: "比版本", en: "Version compare"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.ports
    label: {zh: "端口", en: "Ports"}
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "常量", en: "Constants"}
---
