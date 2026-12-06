---
uid: b1c0a004
id: modecontroller.tests
parent: modecontroller
tags: [tests, quality]
name: {zh: "测试套件", en: "Test Suite"}
description:
  zh: >
      tests/ 下的离线单测（pytest，45 个文件 / 418 例）：全部把路径打到 tmp_path，不联网、不碰真实游戏目录与 runtime。覆盖库扫描布局、激活与依赖、Mod 库安全护栏、崩溃归因与记忆、诊断包、自更新、公告版本区间、ini 体检等。跑法 python -m pytest tests -q。
      
  en: >
      Offline unit tests under tests/ (pytest, 45 files / 418 cases): every path is patched to tmp_path — no network, no touching the real game dir or runtime. Covers library-scan layout, activation and dependencies, library-safety guards, crash attribution and memory, diagnostic bundles, self-update, alert version gating and ini linting. Run: python -m pytest tests -q.
      
revision: 0996f0840d682bc1599012b5c30045c26b60db87
updated_at: "2026-12-06T09:08:40.953Z"
fingerprint: 9f2edf9f47434ce93b0bbb6ae0b216450ed9196c431fbc1e65a252d922914254
source:
  - path: "tests/test_activation.py"
    line: 1
    end_line: 231
  - path: "tests/test_crash_cause.py"
    line: 1
    end_line: 380
  - path: "tests/test_risk_memory.py"
    line: 1
    end_line: 338
---
