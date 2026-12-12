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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.598Z"
fingerprint: c7ef870e33bc84f19e5b944d86c8760289bb799a8ac1edb0f113500dda1496cc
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
