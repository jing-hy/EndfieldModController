---
uid: a15ee1cc
id: modecontroller.tests.launch
parent: modecontroller.tests
tags: [tests]
name: {zh: "启动链路与面板", en: "Launch & Panel"}
description:
  zh: >
      一键启动的顺序与端口注入、热键与统一面板协议、overlay 宿主、第一人称与注入开关、首屏零网络、离线端到端。启动期回归在用户之前就被这里拦住；顺序类改动必须回到这一组。
      
  en: >
      Launch ordering and port injection, hotkey/unified panel protocol, overlay host, first-person and injection switches, first-screen no-network, offline end-to-end. Launch regressions are caught here before a user sees them.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.620Z"
fingerprint: d8dc740b39f1db09a81be954106d18245ea5940ccd4a0204ed20f0ffe8523a72
source:
  - path: "tests/launch/test_component_position_alignment.py"
  - path: "tests/launch/test_controller_ini_lint.py"
  - path: "tests/launch/test_e2e_offline.py"
  - path: "tests/launch/test_firstperson_defaults.py"
  - path: "tests/launch/test_firstperson_sync.py"
  - path: "tests/launch/test_game_dir_subdir_injections.py"
  - path: "tests/launch/test_hot_reload.py"
  - path: "tests/launch/test_hot_reload_semantics.py"
  - path: "tests/launch/test_hotkey_lock_guard.py"
  - path: "tests/launch/test_hotkey_panel.py"
  - path: "tests/launch/test_injection_switches.py"
  - path: "tests/launch/test_injector_backup_externalized.py"
  - path: "tests/launch/test_injecttrace.py"
  - path: "tests/launch/test_launch_dedup.py"
  - path: "tests/launch/test_launch_missing_modules.py"
  - path: "tests/launch/test_launch_pure_helpers.py"
  - path: "tests/launch/test_launch_stability_guards.py"
  - path: "tests/launch/test_launch_stage_progress.py"
  - path: "tests/launch/test_launcher_api.py"
  - path: "tests/launch/test_locked_hotkey.py"
  - path: "tests/launch/test_minimal_injection.py"
  - path: "tests/launch/test_overlay_api.py"
  - path: "tests/launch/test_overlay_gate.py"
  - path: "tests/launch/test_overlay_host.py"
  - path: "tests/launch/test_overlay_html_path.py"
  - path: "tests/launch/test_overlay_window_move.py"
  - path: "tests/launch/test_panel_model.py"
  - path: "tests/launch/test_startup_no_network.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.launch
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.launch
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
