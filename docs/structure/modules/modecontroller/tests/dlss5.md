---
uid: b1d15004
id: modecontroller.tests.dlss5
parent: modecontroller.tests
tags: [tests]
name: {zh: "DLSS5 与 ReShade 测试", en: "DLSS5 & ReShade Tests"}
description:
  zh: >
      DLSS5 / ReShade 侧测试：NRStyle 只报不改的规则、生成 preset 时不砸掉 ReShade 自己的标记、游戏自带 DLSS 时自动停喂帧、游戏目录与渲染 API 探测、显卡代次默认值，以及 OptiScaler 处理。
      
  en: >
      Tests for the DLSS5 / ReShade side: the NRStyle report-only rule, preset generation without clobbering ReShade's own flags, feed auto-disable on native DLSS, game-dir and render-api detection, GPU generation defaults, and OptiScaler handling.
      
revision: 12ec177fe78279cdd8c6e3c25f65e8a926c10714
updated_at: "2026-12-06T05:26:52.991Z"
fingerprint: 7567c9fb03027a2a7f4a8fe8ad98037ec10729d55c11d4fc265a0926b7a99581
source:
  - path: "tests/test_dlss5_preset_and_game_dir.py"
    line: 1
    end_line: 387
  - path: "tests/test_dlss5_nrstyle.py"
    line: 1
    end_line: 166
  - path: "tests/test_reshade_integration.py"
    line: 1
    end_line: 230
  - path: "tests/test_optiscaler_and_clean.py"
    line: 1
    end_line: 175
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.selfcheck.core
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.selfcheck.runtime
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.injection-audit
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.clean-restore
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.launch.importers
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.reshade-deploy
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.observe.memory
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.clean-audit
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.selfcheck.dlss5
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.launch.safe-mode
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.game.safe-mode
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.selfcheck.mods
    label: {zh: "导入并使用", en: "Imports and uses"}
---
