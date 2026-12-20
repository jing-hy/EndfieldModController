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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 2497114348207249245cb5ca2e515f729dce33102c33eabeb711b3691a5b74b2
source:
  - path: "tests/misc/test_alerts.py"
    line: 1
    end_line: 340
  - path: "tests/misc/test_antivirus.py"
    line: 1
    end_line: 124
  - path: "tests/misc/test_elevated_hint.py"
    line: 1
    end_line: 24
  - path: "tests/misc/test_filewatch.py"
    line: 1
    end_line: 260
  - path: "tests/misc/test_filewatch_switch_aware.py"
    line: 1
    end_line: 185
  - path: "tests/misc/test_single_instance.py"
    line: 1
    end_line: 116
  - path: "tests/misc/test_ui_automation.py"
    line: 1
    end_line: 212
  - path: "tests/misc/test_who_is_running.py"
    line: 1
    end_line: 91
  - path: "tests/misc/test_winlocks.py"
    line: 1
    end_line: 74
  - path: "tests/misc/test_zombie_reclaim.py"
    line: 1
    end_line: 79
apis:
  - protocol: rpc
    path: "misc.misc._Env_AlertsTests"
    description:
      zh: >
          _Env_AlertsTests
          
      en: >
          _Env_AlertsTests
          
deps:
  - kind: reference
    to: modecontroller.backend.shell
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.observe
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
