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
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:47:30.364Z"
fingerprint: a61a04d4a6d599cf0331bc33a9de55b686cf9564af35a7c505e92eff96acda7c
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
  - path: "tests/game/test_gameclean_usecases.py"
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
