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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.539Z"
fingerprint: a7e1d2f1d1eb3e9d9c387ef115dc8c5286b4e56f91a64438ebde63f46a7c3946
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
