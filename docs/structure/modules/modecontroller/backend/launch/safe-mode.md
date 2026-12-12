---
uid: 2db2b450
id: modecontroller.backend.launch.safe-mode
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "安全模式与代理", en: "Safe Mode & Proxy"}
description:
  zh: >
      反作弊安全模式与 d3d12 代理切换（原状记忆 + 还原）。
      
  en: >
      Anti-cheat safe mode and d3d12 proxy switching.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.753Z"
fingerprint: c658bd5ed1c31f8cb224625aedc08c721c323d3be395336eb8a3c5c8e23759f8
source:
  - path: "endfieldmodcontroller/launch/safe_mode.py"
    line: 1
    end_line: 263
apis:
  - protocol: rpc
    path: "launch.safe_mode.enable_anti_cheat_safe_mode"
    description:
      zh: >
          enable_anti_cheat_safe_mode 的对外入口。
          
      en: >
          Public entry enable_anti_cheat_safe_mode of Safe Mode & Proxy.
          
  - protocol: rpc
    path: "launch.safe_mode.restore_global_reshade_elevated"
    description:
      zh: >
          restore_global_reshade_elevated 的对外入口。
          
      en: >
          Public entry restore_global_reshade_elevated of Safe Mode & Proxy.
          
  - protocol: rpc
    path: "launch.safe_mode.restore_anti_cheat_safe_mode"
    description:
      zh: >
          restore_anti_cheat_safe_mode 的对外入口。
          
      en: >
          Public entry restore_anti_cheat_safe_mode of Safe Mode & Proxy.
          
  - protocol: rpc
    path: "launch.safe_mode.enable_d3d12_proxy_mode"
    description:
      zh: >
          Use the game-directory ReShade as ``d3d12.dll`` and hide ``dxgi.dll``.
          
      en: >
          Public entry enable_d3d12_proxy_mode of Safe Mode & Proxy.
          
  - protocol: rpc
    path: "launch.safe_mode.restore_d3d12_proxy_mode"
    description:
      zh: >
          restore_d3d12_proxy_mode 的对外入口。
          
      en: >
          Public entry restore_d3d12_proxy_mode of Safe Mode & Proxy.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.spawn
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.xxmi-config
    label: {zh: "导入并使用", en: "imports and uses"}
---
