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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
fingerprint: 985deab978ae8bcf3b5cea6324b676d5a3bb3be19dc6a45fe266e35e1ff184d6
source:
  - path: "endfieldmodcontroller/usecases/config/paths.py"
    line: 1
    end_line: 199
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
