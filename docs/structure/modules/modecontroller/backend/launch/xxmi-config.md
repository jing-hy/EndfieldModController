---
uid: 8189747d
id: modecontroller.backend.launch.xxmi-config
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "XXMI 配置", en: "XXMI Config"}
description:
  zh: >
      XXMI 侧配置读写：可用性、游戏目录、额外库、注入状态。
      
  en: >
      XXMI configuration reads and writes.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.749Z"
fingerprint: ef14bdd6a6932d33548f109c2f13ff9c9f39c96cdf29637148c55ad3c4c39da6
source:
  - path: "endfieldmodcontroller/launch/xxmi_config.py"
    line: 1
    end_line: 305
apis:
  - protocol: rpc
    path: "launch.xxmi_config.dlss5_injection_status"
    description:
      zh: >
          当前 DLSS5/第一人称注入状态，供 UI 与自检使用。
          
      en: >
          Public entry dlss5_injection_status of XXMI Config.
          
  - protocol: rpc
    path: "launch.xxmi_config.ensure_xxmi_available"
    description:
      zh: >
          确保有一个能用的 XXMI Launcher：留空 → 找内置；内置没有 → **自动下载安装**。
          
      en: >
          Public entry ensure_xxmi_available of XXMI Config.
          
  - protocol: rpc
    path: "launch.xxmi_config.configure_xxmi_extra_libraries"
    description:
      zh: >
          Add the ReShade DLL to XXMI's EFMI extra_libraries list.
          
      en: >
          Public entry configure_xxmi_extra_libraries of XXMI Config.
          
  - protocol: rpc
    path: "launch.xxmi_config.ensure_xxmi_game_folder"
    description:
      zh: >
          把游戏目录写进 XXMI 配置的 `Importers.EFMI.Importer.game_folder`。
          
      en: >
          Public entry ensure_xxmi_game_folder of XXMI Config.
          
  - protocol: rpc
    path: "launch.xxmi_config.restore_xxmi_extra_libraries"
    description:
      zh: >
          restore_xxmi_extra_libraries 的对外入口。
          
      en: >
          Public entry restore_xxmi_extra_libraries of XXMI Config.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.procs
    label: {zh: "导入并使用", en: "imports and uses"}
---
