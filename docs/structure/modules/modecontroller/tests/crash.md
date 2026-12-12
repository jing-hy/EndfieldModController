---
uid: c58abd28
id: modecontroller.tests.crash
parent: modecontroller.tests
tags: [tests]
name: {zh: "崩溃判定与取证", en: "Crash Verdict & Forensics"}
description:
  zh: >
      崩溃判定与证据装配、取证（crt 对话框 / NR / Streamline）、风险记忆、内核不稳、显卡驱动崩溃与设备证据。判"是不是我们的问题"这条链路只在这里被钉住。
      
  en: >
      Crash verdict and evidence assembly, forensics (crt dialogs / NR / Streamline), risk memory, kernel instability, GPU-driver crashes and device evidence. The did-we-cause-it chain is pinned here.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.894Z"
fingerprint: 87cf240a7534b564b26188a5178de0f649d712c6a2d4654d024af9073ebca56e
source:
  - path: "tests/crash/test_crash_cause.py"
  - path: "tests/crash/test_crash_evidence.py"
  - path: "tests/crash/test_crash_forensics.py"
  - path: "tests/crash/test_deviceinfo.py"
  - path: "tests/crash/test_driver_evidence_and_streamline_autofix.py"
  - path: "tests/crash/test_gpu_driver_crash.py"
  - path: "tests/crash/test_kernel_instability.py"
  - path: "tests/crash/test_risk_memory.py"
apis:
  - protocol: rpc
    path: "crash.test_crash_cause.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Crash Verdict & Forensics.
          
  - protocol: rpc
    path: "crash.test_crash_cause.test_mod_conflict_wins_over_generic_crash"
    description:
      zh: >
          test_mod_conflict_wins_over_generic_crash 的对外入口。
          
      en: >
          Public entry test_mod_conflict_wins_over_generic_crash of Crash Verdict & Forensics.
          
  - protocol: rpc
    path: "crash.test_crash_cause.test_crash_without_conflict_stays_generic"
    description:
      zh: >
          test_crash_without_conflict_stays_generic 的对外入口。
          
      en: >
          Public entry test_crash_without_conflict_stays_generic of Crash Verdict & Forensics.
          
  - protocol: rpc
    path: "crash.test_crash_cause.test_no_conflict_record_at_all_stays_generic"
    description:
      zh: >
          test_no_conflict_record_at_all_stays_generic 的对外入口。
          
      en: >
          Public entry test_no_conflict_record_at_all_stays_generic of Crash Verdict & Forensics.
          
  - protocol: rpc
    path: "crash.test_crash_cause.test_normal_exit_is_not_crash"
    description:
      zh: >
          test_normal_exit_is_not_crash 的对外入口。
          
      en: >
          Public entry test_normal_exit_is_not_crash of Crash Verdict & Forensics.
          
  - protocol: rpc
    path: "crash.test_crash_cause.test_baseline_ok_when_sizes_match"
    description:
      zh: >
          test_baseline_ok_when_sizes_match 的对外入口。
          
      en: >
          Public entry test_baseline_ok_when_sizes_match of Crash Verdict & Forensics.
          
deps:
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.risk
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
