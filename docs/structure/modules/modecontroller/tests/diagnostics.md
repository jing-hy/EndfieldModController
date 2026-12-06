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
      
revision: e0e2ea9f053060a1e6b6afc773b43a9dc1812e3d
updated_at: "2026-12-06T12:22:17.539Z"
fingerprint: e2fc4ec9c3ea0d268020ccd59e0ce4fa9297fec160534845421804a0482198f3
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
