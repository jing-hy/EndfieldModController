---
uid: b1d15007
id: modecontroller.tests.upkeep
parent: modecontroller.tests
tags: [tests]
name: {zh: "运维与数据测试", en: "Upkeep & Data Tests"}
description:
  zh: >
      运维与数据的测试：Mod 移出库（含「修复功能已移除」的回归钉）、库备份、Poser 插件、角色表同步、乳摇参数同步、公告版本过滤，以及完整性检查链。
      
  en: >
      Tests for upkeep and data: mod removal into trash (plus a regression pin that the repair feature is gone), library backup, the Poser plugin, character-table sync, jiggle-parameter sync, alert version gating, and the integrity check chain.
      
revision: 866c08825ec9ae9bd57c55fad918d76001f63c6b
updated_at: "2026-12-03T16:11:49.342Z"
fingerprint: daedcd64bab3c600a2bda6dc8471562a200ed0059033cad9103a768e68178085
source:
  - path: "tests/test_modlib.py"
  - path: "tests/test_mod_backup.py"
    line: 2
    end_line: 268
  - path: "tests/test_poser.py"
    line: 2
    end_line: 272
  - path: "tests/test_alerts.py"
    line: 2
    end_line: 218
  - path: "tests/test_integrity.py"
    line: 2
    end_line: 214
apis: []
---
