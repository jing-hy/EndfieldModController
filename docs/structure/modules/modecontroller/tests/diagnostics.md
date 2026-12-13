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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.998Z"
fingerprint: c3cb653adf6b66a26a9648967091037706ba60ac8d8eb6dee97aaa5210c479fa
source:
  - path: "tests/diagnostics/test_diagnosis_collects_logs.py"
  - path: "tests/diagnostics/test_diagnosis_files.py"
  - path: "tests/diagnostics/test_diagnosis_wiring.py"
  - path: "tests/diagnostics/test_diagnostics_capture.py"
  - path: "tests/diagnostics/test_graphics_stack_report.py"
  - path: "tests/diagnostics/test_log_wording_no_misleading.py"
  - path: "tests/diagnostics/test_stale_temp_cleanup.py"
apis:
  - protocol: rpc
    path: "diagnostics.test_diagnosis_collects_logs.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Diagnostics & Logs.
          
  - protocol: rpc
    path: "diagnostics.test_diagnosis_collects_logs.test_main_launch_log_is_collected"
    description:
      zh: >
          ★ `runtime\launch.log`（主日志）必须进包 —— 它在 runtime 根、不在 logs\ 里。
          
      en: >
          Public entry test_main_launch_log_is_collected of Diagnostics & Logs.
          
  - protocol: rpc
    path: "diagnostics.test_diagnosis_collects_logs.test_subdirectory_arcnames_do_not_get_silently_dropped"
    description:
      zh: >
          ★★ **带子目录的 arcname 不能静默丢**（这个坑让整批 291 份日志一份都没进包）。
          
      en: >
          Public entry test_subdirectory_arcnames_do_not_get_silently_dropped of Diagnostics & Logs.
          
  - protocol: rpc
    path: "diagnostics.test_diagnosis_collects_logs.test_game_crash_reports_are_collected"
    description:
      zh: >
          ★ 游戏的崩溃报告（**带堆栈**那份）必须收 —— 这是 issue16 查不动的根因。
          
      en: >
          Public entry test_game_crash_reports_are_collected of Diagnostics & Logs.
          
  - protocol: rpc
    path: "diagnostics.test_diagnosis_collects_logs.test_player_prev_log_is_collected"
    description:
      zh: >
          ★ 游戏 `Player-prev.log` 也要（崩溃那次常常只剩它完整）。
          
      en: >
          Public entry test_player_prev_log_is_collected of Diagnostics & Logs.
          
  - protocol: rpc
    path: "diagnostics.test_diagnosis_files.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Diagnostics & Logs.
          
deps:
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.logs
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
