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
      
revision: 568e83c7d3f2aa032719acbd84f7e677561c25ea
updated_at: "2026-12-06T16:03:46.517Z"
fingerprint: 24108fcf48cdb397b572779c823808aa3056873caea981d57437b7343156f80f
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
