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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.391Z"
fingerprint: 391f766a38e09a0ab867d5410deefaf5e762b154eb1ffd79cf6cd5ce00924cc9
source:
  - path: "tests/config/test_config_data_root_relocation.py"
  - path: "tests/config/test_config_unsaved_changes.py"
  - path: "tests/config/test_desktop_root.py"
  - path: "tests/config/test_edition.py"
  - path: "tests/config/test_lenient_json.py"
  - path: "tests/config/test_settings_extras.py"
  - path: "tests/config/test_switch_persist_roundtrip.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.config
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.settings
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
