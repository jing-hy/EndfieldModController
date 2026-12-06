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
      
revision: 12ec177fe78279cdd8c6e3c25f65e8a926c10714
updated_at: "2026-12-06T05:26:52.995Z"
fingerprint: cf8f1518ea6df850b4dbe8e1f55540a97d743d5447920e0cfdf392e35172ea74
source:
  - path: "tests/test_modlib.py"
    line: 1
    end_line: 71
  - path: "tests/test_mod_backup.py"
    line: 1
    end_line: 282
  - path: "tests/test_poser.py"
    line: 1
    end_line: 490
  - path: "tests/test_alerts.py"
    line: 1
    end_line: 309
  - path: "tests/test_integrity.py"
    line: 1
    end_line: 227
apis: []
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.store
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.upkeep.alerts
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.deps
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.update
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.settings
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.mods
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.risk
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.launch
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.inject-guard
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.plugins
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.archive-import
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.state
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.logs
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.maintenance
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.download
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.poser
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.selfcheck.integrity
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.jiggle
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.upkeep.modlib
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.upkeep.modbackup
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.clean-restore
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.clean-audit
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.selfcheck.mods
    label: {zh: "导入并使用", en: "Imports and uses"}
---
