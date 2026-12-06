---
uid: 1daa2969
id: modecontroller.tests.diagnostics
parent: modecontroller.tests
tags: [tests]
name: {zh: "诊断包与日志", en: "Diagnostics & Logs"}
description:
  zh: >
      诊断包采集范围与 zip 条目、日志文案不许误导、临时残留清理、图形栈事实采集。用户报故障时我们能不能拿到现场，取决于这一组。
      
  en: >
      Diagnostic bundle scope and zip entries, non-misleading log wording, stale temp cleanup, graphics-stack facts. Whether we can see the user scene at all depends on this group.
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.413Z"
fingerprint: 7c5b1c499263da8240045fe1f8cb1d9edf587c1c5177963114ea477989ea53f7
source:
  - path: "tests/diagnostics/test_diagnosis_collects_logs.py"
  - path: "tests/diagnostics/test_diagnosis_files.py"
  - path: "tests/diagnostics/test_diagnosis_wiring.py"
  - path: "tests/diagnostics/test_diagnostics_capture.py"
  - path: "tests/diagnostics/test_graphics_stack_report.py"
  - path: "tests/diagnostics/test_log_wording_no_misleading.py"
  - path: "tests/diagnostics/test_stale_temp_cleanup.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.logs
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
