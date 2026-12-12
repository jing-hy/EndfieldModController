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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.586Z"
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
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.risk
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
