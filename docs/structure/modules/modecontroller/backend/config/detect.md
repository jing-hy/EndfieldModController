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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.328Z"
fingerprint: 4bf3aa33b2acd9cb7fc38d13bdcd99289983e2cf5fd3b25f75853d3c50e46f38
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
