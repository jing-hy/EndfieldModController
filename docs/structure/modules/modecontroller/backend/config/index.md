---
uid: b1c0b002
id: modecontroller.backend.config
parent: modecontroller.backend
tags: [config]
name: {zh: "配置与路径", en: "Config & Paths"}
description:
  zh: >
      配置模型与路径推导：AppConfig 数据类（库/运行/中转/游戏目录路径与几十个开关）、原子写与损坏配置隔离、老配置迁移，加上磁盘小工具（原子写、Mod 库重叠护栏）与全项目唯一的版本号/仓库常量。
      
  en: >
      Configuration model and path derivation: the AppConfig dataclass (library/runtime/staging/game paths, dozens of switches), atomic save with corruption quarantine, old-config migration, plus disk helpers (atomic writes, library-overlap guard) and the single source of version/repo constants.
      
revision: 5ab3199b627be2911ff87c6a821aa7fe5c883fd6
updated_at: "2026-12-06T02:38:45.832Z"
fingerprint: eec37803b19a8276320322bd8a48e9eedb53ab3bd7b37f28773473cba98c2547
source:
  - path: "endfieldmodcontroller/config.py"
    line: 1
    end_line: 1619
  - path: "endfieldmodcontroller/fsutil.py"
    line: 1
    end_line: 352
  - path: "endfieldmodcontroller/version.py"
    line: 1
    end_line: 101
---
