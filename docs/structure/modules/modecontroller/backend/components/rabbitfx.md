---
uid: 3956977a
id: modecontroller.backend.components.rabbitfx
parent: modecontroller.backend.components
name: {zh: "RabbitFX 随包", en: "Bundled RabbitFX"}
description:
  zh: >
      RabbitFX（6 KB 的前置 shader 库）随包分发、展开与升级：放 assets/rabbitfx，启动自检时展开到 Mod 库 _deps。
      
  en: >
      Bundles, expands and upgrades RabbitFX (a 6 KB shared shader library) from assets/rabbitfx into the Mod library's _deps during the startup self-check.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.481Z"
fingerprint: 5c51a754f4c7e24b0d0c8fc1edb03811ac82e081ee44c3872f9d1409c6246d68
source:
  - path: "endfieldmodcontroller/rabbitfx.py"
    line: 1
    end_line: 396
apis:
  - protocol: rpc
    path: "ensure_bundled"
    description:
      zh: >
          确保随包版本已展开
          
      en: >
          Ensure the bundled copy is expanded
          
  - protocol: rpc
    path: "is_installed"
    description:
      zh: >
          是否已安装
          
      en: >
          Whether it is installed
          
  - protocol: rpc
    path: "bundled_version"
    description:
      zh: >
          随包版本号
          
      en: >
          Bundled version
          
  - protocol: rpc
    path: "local_version"
    description:
      zh: >
          本地已装版本号
          
      en: >
          Installed version
          
  - protocol: rpc
    path: "install_dir"
    description:
      zh: >
          安装位置
          
      en: >
          Install directory
          
  - protocol: rpc
    path: "latest_upstream"
    description:
      zh: >
          上游最新版本信息
          
      en: >
          Latest upstream info
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
