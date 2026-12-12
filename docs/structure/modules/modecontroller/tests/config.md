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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.891Z"
fingerprint: 3b40d85c8abc986cf98bb027348d5a4107bf70d633136a3042741b42f1a2ad25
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
