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
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.944Z"
fingerprint: a5b21ae573bba9cca434689950b1833222f7a387b6abb6f1ee4df7b9f681591e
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
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
---
