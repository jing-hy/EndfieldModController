---
uid: 3386cffb
id: modecontroller.backend.launch.efmi-layout
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "EFMI 位置与部署", en: "EFMI Layout & Deploy"}
description:
  zh: >
      EFMI / loader 的位置探测、健全性判定与部署。
      
  en: >
      EFMI/loader location detection and deployment.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.946Z"
fingerprint: 1d03d9dcafe2f79e61f2d0a220340973bbee47d39e84f72d12cc2c5b1098c621
source:
  - path: "endfieldmodcontroller/launch/efmi_layout.py"
    line: 1
    end_line: 450
apis:
  - protocol: rpc
    path: "launch.efmi_layout.xxmi_importer_folder"
    description:
      zh: >
          XXMI 配置里「当前生效那个 importer 的运行目录」——原值 + 解析后的绝对路径。
          
      en: >
          Public entry xxmi_importer_folder of EFMI Layout & Deploy.
          
  - protocol: rpc
    path: "launch.efmi_layout.xxmi_foreign_loader"
    description:
      zh: >
          XXMI **自己会去注入**、但落在这个 XXMI 目录树之外的那份 `d3d11.dll`（没有则 None）。
          
      en: >
          Public entry xxmi_foreign_loader of EFMI Layout & Deploy.
          
  - protocol: rpc
    path: "launch.efmi_layout.ensure_efmi_importer_folder"
    description:
      zh: >
          把 XXMI 的 `importer_folder` 纠正成**真正的 EFMI 运行目录**（不对就自动改）。
          
      en: >
          Public entry ensure_efmi_importer_folder of EFMI Layout & Deploy.
          
  - protocol: rpc
    path: "launch.efmi_layout.active_efmi_loader"
    description:
      zh: >
          **当前生效那个 XXMI 自己的 EFMI loader（`d3d11.dll`）**在哪。
          
      en: >
          Public entry active_efmi_loader of EFMI Layout & Deploy.
          
  - protocol: rpc
    path: "launch.efmi_layout.ensure_efmi_loader_deployed"
    description:
      zh: >
          把 XXMI **包目录**里的 `d3d11.dll` 提前部署到 `EFMI\d3d11.dll`（返回给人看的一句话）。
          
      en: >
          Public entry ensure_efmi_loader_deployed of EFMI Layout & Deploy.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
