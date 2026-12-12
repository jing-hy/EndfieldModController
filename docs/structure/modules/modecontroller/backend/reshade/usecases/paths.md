---
uid: 45592cf8
id: modecontroller.backend.reshade.usecases.paths
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "清单落点", en: "Manifest Locations"}
description:
  zh: >
      五份状态文件放在哪（集成文件 / 安全模式 / dxgi 交换 / 全局应用 / 注入清理）：纯路径推导，零 IO。
      
  en: >
      Where the five state files live (integration, safe mode, dxgi swap, global apps, injection clean-up): pure path derivation, zero IO.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.815Z"
fingerprint: 8dcb6f41803027876a07cf39d7b5a34291ce77648ba5e48da21f2f4582b8958d
source:
  - path: "endfieldmodcontroller/usecases/reshade/paths.py"
    line: 1
    end_line: 37
apis:
  - protocol: rpc
    path: "reshade.paths.existing_manifest_path"
    description:
      zh: >
          我们装进游戏目录的那套集成文件（装了什么、原件备份叫什么的索引）。
          
      en: >
          Public entry existing_manifest_path of Manifest Locations.
          
  - protocol: rpc
    path: "reshade.paths.safe_mode_manifest_path"
    description:
      zh: >
          安全模式动过哪些文件（代理改名 / 收编 dll / 全局应用项）。
          
      en: >
          Public entry safe_mode_manifest_path of Manifest Locations.
          
  - protocol: rpc
    path: "reshade.paths.d3d12_swap_manifest_path"
    description:
      zh: >
          dxgi→d3d12 代理交换的原状。
          
      en: >
          Public entry d3d12_swap_manifest_path of Manifest Locations.
          
  - protocol: rpc
    path: "reshade.paths.global_reshade_manifest_path"
    description:
      zh: >
          全局 `ReShadeApps.ini` 的改动记录。
          
      en: >
          Public entry global_reshade_manifest_path of Manifest Locations.
          
  - protocol: rpc
    path: "reshade.paths.injection_manifest_path"
    description:
      zh: >
          被停用的注入物（proxy / plugin 载荷）怎么还回去。
          
      en: >
          Public entry injection_manifest_path of Manifest Locations.
          
deps:
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
