---
uid: b1d15005
id: modecontroller.tests.crash
parent: modecontroller.tests
tags: [tests]
name: {zh: "崩溃与守护测试", en: "Crash & Watchdog Tests"}
description:
  zh: >
      崩溃侧的测试：判定规则（只有真的上传转储才算崩）、崩溃记忆（含“跑通就移出”那条新行为）、关键文件守护，以及设备信息报告。
      
  en: >
      Tests for the crash side: the verdict rules (only an uploaded dump counts), crash memory including the forget-on-success behaviour, the key-file watchdog, and device reporting.
      
revision: 0996f0840d682bc1599012b5c30045c26b60db87
updated_at: "2026-12-06T09:08:40.953Z"
fingerprint: acb77182efa0dcad25845b8c7502a63d0370e813fac73a33aa9f2ba433da67fa
source:
  - path: "tests/test_crash_cause.py"
    line: 2
    end_line: 326
  - path: "tests/test_risk_memory.py"
    line: 2
    end_line: 263
  - path: "tests/test_filewatch.py"
    line: 1
    end_line: 229
  - path: "tests/test_deviceinfo.py"
    line: 1
    end_line: 65
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.memory
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.file-watch
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.conflict-state
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.classify
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.evidence
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.bundle
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.device
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.diag-bundle
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
