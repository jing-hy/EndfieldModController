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
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.225Z"
fingerprint: b89b5fd621a6ebed4630d7fee4cdd8ce2b8f86881265c34ac41fd1f4e364fdbd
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
