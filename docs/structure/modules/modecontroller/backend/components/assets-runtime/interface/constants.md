---
uid: a1c0c002
id: modecontroller.backend.components.assets-runtime.interface.constants
parent: modecontroller.backend.components.assets-runtime.interface
tags: [assets, constants]
name: {zh: "资产常量", en: "Asset Constants"}
description:
  zh: >
      随包资产的纯数据口径：资产组与清单名、分卷块大小、临时文件后缀、哈希阈值、DLSS5 运行库的变体顺序与 fatbin 魔数、退役 NR 引擎名单、资产包与停用区目录名。零 IO、零判断，接口层与用例层读同一份。
      
  en: >
      Pure-data constants shared by every asset module: group/manifest names, chunk size, temp suffix, hashing thresholds, DLSS5 runtime variant order and fatbin magic, retired NR addon names, bundle and disabled-dir names. No IO, no logic.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.498Z"
fingerprint: cb48070afc26c9f25ae44ec7f9921656af0470e3da04a0dad19967931af447b1
source:
  - path: "endfieldmodcontroller/assets/constants.py"
    line: 1
    end_line: 108
apis:
  - protocol: rpc
    path: "components.constants.ASSET_GROUPS"
    description:
      zh: >
          ASSET_GROUPS
          
      en: >
          ASSET_GROUPS
          
---
