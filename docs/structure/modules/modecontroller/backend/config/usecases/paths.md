---
uid: 1613bc28
id: modecontroller.backend.config.usecases.paths
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "需探测的路径规则", en: "Probe-backed Path Rules"}
description:
  zh: >
      表面上是算个路径、实际要问磁盘的那几条：XXMI 启动器的四条回落、EFMI 目录与 dll 的包目录回退、乳摇根/exe/工具目录、ReShade 底座的留空回落、目录创建护栏（绝不在数据根之外的历史残留位置凭空建目录）。
      
  en: >
      The rules that look like arithmetic but must ask the disk: the four XXMI launcher fallbacks, the EFMI folder and its packaged dll fallback, the jiggle root/exe/tool dir, the ReShade base fallback when blank, and the directory-creation guard that never resurrects stale locations outside the data root.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:46:45.543Z"
fingerprint: 38883950a7ad4364ad5ab6262d518ee5985082deb615d9df962ea57b22fc9e03
source:
  - path: "endfieldmodcontroller/usecases/config/paths.py"
    line: 1
    end_line: 220
apis:
  - protocol: rpc
    path: "config.usecases.paths:xxmi_launcher_path"
    description:
      zh: >
          XXMI 启动器的四条回落
          
      en: >
          The four XXMI launcher fallbacks
          
  - protocol: rpc
    path: "config.usecases.paths:efmi_dir"
    description:
      zh: >
          EFMI 目录（判目录不判 dll）
          
      en: >
          EFMI folder (not the dll)
          
  - protocol: rpc
    path: "config.usecases.paths:ensure_dirs"
    description:
      zh: >
          建目录但不在残留位置重建
          
      en: >
          Create dirs, not stale ones
          
deps:
  - kind: call
    to: modecontroller.backend.config.paths
    label: {zh: "用纯推导解析路径", en: "Resolves with pure rules"}
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "查存在与探测", en: "Checks existence"}
---
