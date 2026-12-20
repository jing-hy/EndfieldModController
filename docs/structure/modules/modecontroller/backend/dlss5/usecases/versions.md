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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: acd4de310b8850e8b44ffd13fac70dac79a120c5f8851f968519c4adfdd42eaa
source:
  - path: "endfieldmodcontroller/usecases/dlss5/versions.py"
    line: 1
    end_line: 70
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
