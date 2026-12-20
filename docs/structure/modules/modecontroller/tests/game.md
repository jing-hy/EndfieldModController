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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 6885146b1e995ecab106a4716808976e7633559ab02b7a2986e69c5a67243781
source:
  - path: "tests/game/test_baseline_repair.py"
    line: 1
    end_line: 118
  - path: "tests/game/test_clean_and_backup_judgements.py"
    line: 1
    end_line: 195
  - path: "tests/game/test_force_repair.py"
    line: 1
    end_line: 207
  - path: "tests/game/test_game_clean_auto.py"
    line: 1
    end_line: 377
  - path: "tests/game/test_game_clean_user_config.py"
    line: 1
    end_line: 68
  - path: "tests/game/test_game_original.py"
    line: 1
    end_line: 282
  - path: "tests/game/test_game_original_official.py"
    line: 1
    end_line: 333
  - path: "tests/game/test_integrity.py"
    line: 1
    end_line: 250
  - path: "tests/game/test_integrity_respects_switches.py"
    line: 1
    end_line: 75
  - path: "tests/game/test_integrity_xxmi_root.py"
    line: 1
    end_line: 69
  - path: "tests/game/test_optiscaler_and_clean.py"
    line: 1
    end_line: 179
  - path: "tests/game/test_pso_cache.py"
    line: 1
    end_line: 87
  - path: "tests/game/test_restore_blockers.py"
    line: 1
    end_line: 227
  - path: "tests/game/test_restore_vanilla_switches.py"
    line: 1
    end_line: 115
  - path: "tests/game/test_gameclean_usecases.py"
    line: 1
    end_line: 553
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
