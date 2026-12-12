---
uid: 7f328a10
id: modecontroller.tests.config
parent: modecontroller.tests
tags: [tests]
name: {zh: "配置与数据根", en: "Config & Data Root"}
description:
  zh: >
      配置原子写与损坏隔离、数据根迁移、发行形态、宽松 JSON、开关持久化往返、桌面启动搬家。配置被写坏会连带所有功能，所以单独一组。
      
  en: >
      Atomic config writes and corruption isolation, data-root relocation, edition, lenient JSON, switch persistence round-trips, desktop-launch relocation.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.601Z"
fingerprint: eb819297be6f3eb1cb3866053b8d9ce116937d7ae905baf2d18e05a90deaff44
source:
  - path: "tests/config/test_config_data_root_relocation.py"
  - path: "tests/config/test_config_unsaved_changes.py"
  - path: "tests/config/test_desktop_root.py"
  - path: "tests/config/test_edition.py"
  - path: "tests/config/test_lenient_json.py"
  - path: "tests/config/test_settings_extras.py"
  - path: "tests/config/test_switch_persist_roundtrip.py"
apis:
  - protocol: rpc
    path: "config.config.STAGING_TAIL"
    description:
      zh: >
          STAGING_TAIL
          
      en: >
          STAGING_TAIL
          
deps:
  - kind: reference
    to: modecontroller.backend.config
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.settings
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
