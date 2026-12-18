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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:42:32.043Z"
fingerprint: c84541a190c321fe2df3bf2af78ed219a0029a4b9993ea4e9dfe504388bd75cc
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
apis:
  - protocol: rpc
    path: "game.test_baseline_repair.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Game Directory.
          
  - protocol: rpc
    path: "game.test_baseline_repair.test_repair_restores_the_baseline_and_keeps_a_backup"
    description:
      zh: >
          test_repair_restores_the_baseline_and_keeps_a_backup 的对外入口。
          
      en: >
          Public entry test_repair_restores_the_baseline_and_keeps_a_backup of Game Directory.
          
  - protocol: rpc
    path: "game.test_baseline_repair.test_repair_never_touches_online_components"
    description:
      zh: >
          在线组件（`dlss5-feed.addon64`）**不自动修** —— 它本来就允许换成上游最新版。
          
      en: >
          Public entry test_repair_never_touches_online_components of Game Directory.
          
  - protocol: rpc
    path: "game.test_baseline_repair.test_missing_asset_is_repaired_too"
    description:
      zh: >
          整个文件丢了也能补回来（"缺失"同样属于随包不一致）。
          
      en: >
          Public entry test_missing_asset_is_repaired_too of Game Directory.
          
  - protocol: rpc
    path: "game.test_baseline_repair.test_inventory_lists_files_with_hash_and_baseline_mark"
    description:
      zh: >
          test_inventory_lists_files_with_hash_and_baseline_mark 的对外入口。
          
      en: >
          Public entry test_inventory_lists_files_with_hash_and_baseline_mark of Game Directory.
          
  - protocol: rpc
    path: "game.test_clean_and_backup_judgements.env"
    description:
      zh: >
          假数据根 + 假游戏目录（净化判据全都对着它跑）。
          
      en: >
          Public entry env of Game Directory.
          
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
