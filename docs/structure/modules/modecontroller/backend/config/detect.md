---
uid: b1d12006
id: modecontroller.backend.config.detect
parent: modecontroller.backend.config
tags: [detect]
name: {zh: "路径自动探测", en: "Path Auto-Detection"}
description:
  zh: >
      在别人机器上把东西找出来：游戏目录（启动器布局 + 扫盘）、XXMI、旧版 migoto loader、官方启动器、乳摇安装位置，每项都带进程内缓存。三条约定是踩出来的：空结果不进缓存、界面只读缓存不触发扫盘、打包后不能用 __file__ 派生。
      
  en: >
      Find things on a stranger's machine: the game directory (launcher layouts plus a scan), XXMI, a legacy migoto loader, the official launcher, and the jiggle install, each cached in-process. Three rules came from real bugs: never cache an empty result, let the UI read the cache only, and never derive paths from __file__ when frozen.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.661Z"
fingerprint: c93c5f3b3fb5c53a526f7ee49321b78ad96c9d1523eb37cae8e0ddfeb7dae1b1
source:
  - path: "endfieldmodcontroller/config_detect.py"
    line: 1
    end_line: 296
apis:
  - protocol: rpc
    path: "config_detect:auto_detect_game_dir"
    description:
      zh: >
          找游戏目录（配置、启动器布局、扫盘三条路）
          
      en: >
          Locate the game (config, layouts, scan)
          
  - protocol: rpc
    path: "config_detect:auto_detect_xxmi"
    description:
      zh: >
          找 XXMI 安装位置（你自己的或内置那份）
          
      en: >
          Locate an XXMI install (yours or built-in)
          
  - protocol: rpc
    path: "config_detect:cached_detect"
    description:
      zh: >
          读缓存的探测结果，故意不触发扫描
          
      en: >
          Read a cached result, never scanning
          
  - protocol: rpc
    path: "config_detect:available_drives"
    description:
      zh: >
          枚举盘符，不写死任何盘
          
      en: >
          Enumerate drives, hardcoding none
          
deps:
  - kind: call
    to: modecontroller.backend.config.roots
    label: {zh: "用数据根与工作区根找内嵌组件", en: "Uses data root and repo root"}
---
