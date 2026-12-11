---
uid: 911d18e3
id: modecontroller.tests.misc
parent: modecontroller.tests
tags: [tests]
name: {zh: "外壳与杂项", en: "Shell & Misc"}
description:
  zh: >
      单实例与进程锁、僵尸进程回收、文件守护提示（杀软白名单）、公告、杀软探测、UI 自动化、提权提示。这些没有独立领域，但出事时用户最先感知。
      
  en: >
      Single instance and process locks, zombie reclamation, file-watch prompts, alerts, antivirus detection, UI automation, elevation hints.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.410Z"
fingerprint: 3a1bd95b7faf95cccd7435514ee1dc8c513529a4e30abf24dc22a6e1f806d363
source:
  - path: "tests/misc/test_alerts.py"
  - path: "tests/misc/test_antivirus.py"
  - path: "tests/misc/test_elevated_hint.py"
  - path: "tests/misc/test_filewatch.py"
  - path: "tests/misc/test_filewatch_switch_aware.py"
  - path: "tests/misc/test_single_instance.py"
  - path: "tests/misc/test_ui_automation.py"
  - path: "tests/misc/test_who_is_running.py"
  - path: "tests/misc/test_winlocks.py"
  - path: "tests/misc/test_zombie_reclaim.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.shell
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
