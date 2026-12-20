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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 4c1ecfabe093e34cba3fb79d81a991aaad9f7ea69c48bf2a23cda59a29a12afa
source:
  - path: "tests/config/test_config_data_root_relocation.py"
    line: 1
    end_line: 328
  - path: "tests/config/test_config_unsaved_changes.py"
    line: 1
    end_line: 156
  - path: "tests/config/test_desktop_root.py"
    line: 1
    end_line: 306
  - path: "tests/config/test_edition.py"
    line: 1
    end_line: 165
  - path: "tests/config/test_lenient_json.py"
    line: 1
    end_line: 78
  - path: "tests/config/test_settings_extras.py"
    line: 1
    end_line: 199
  - path: "tests/config/test_switch_persist_roundtrip.py"
    line: 1
    end_line: 54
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
