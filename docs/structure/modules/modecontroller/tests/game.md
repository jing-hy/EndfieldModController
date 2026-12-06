---
uid: ed5650dc
id: modecontroller.tests.game
parent: modecontroller.tests
tags: [tests]
name: {zh: "游戏目录", en: "Game Directory"}
description:
  zh: >
      净化与还原（备份式、内容级判定）、原版基线、系统模块劫持、完整性自检、着色器缓存清理。改游戏目录必须可还原，这条靠这一组守。
      
  en: >
      Clean and restore (backup-based, content-level), vanilla baselines, system-module hijacking, integrity self-check, shader cache cleanup.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.276Z"
fingerprint: 9ca98aeeaff45dd7c8c7640d07ea48b188ddb05736fb4a48038987b21bd02d02
source:
  - path: "tests/game/test_baseline_repair.py"
  - path: "tests/game/test_clean_and_backup_judgements.py"
  - path: "tests/game/test_force_repair.py"
  - path: "tests/game/test_game_clean_auto.py"
  - path: "tests/game/test_game_clean_user_config.py"
  - path: "tests/game/test_game_original.py"
  - path: "tests/game/test_game_original_official.py"
  - path: "tests/game/test_integrity.py"
  - path: "tests/game/test_integrity_respects_switches.py"
  - path: "tests/game/test_integrity_xxmi_root.py"
  - path: "tests/game/test_optiscaler_and_clean.py"
  - path: "tests/game/test_pso_cache.py"
  - path: "tests/game/test_restore_blockers.py"
  - path: "tests/game/test_restore_vanilla_switches.py"
  - path: "tests/game/test_system_module_hijack.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.game
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.selfcheck
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.upkeep
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
