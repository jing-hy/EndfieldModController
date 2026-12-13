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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T16:07:55.394Z"
fingerprint: 3eafe6f4340dba5f304cc6a46100f7c8968f841b94b53933c551877cfc3c37bf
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
  - path: "tests/launch/test_launch_staging_consistency.py"
apis:
  - protocol: rpc
    path: "launch.test_component_position_alignment.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Launch & Panel.
          
  - protocol: rpc
    path: "launch.test_component_position_alignment.test_disabled_component_must_not_stay_in_root"
    description:
      zh: >
          ★ 关着的组件不能留在根目录（留在那儿 = ReShade 会加载它 = 开关形同虚设）。
          
      en: >
          Public entry test_disabled_component_must_not_stay_in_root of Launch & Panel.
          
  - protocol: rpc
    path: "launch.test_component_position_alignment.test_expand_is_followed_by_a_realign"
    description:
      zh: >
          ★★ **顺序判据**（这次的真根因）：`ensure_all` 之后必须再对齐一次插件位置。
          
      en: >
          Public entry test_expand_is_followed_by_a_realign of Launch & Panel.
          
  - protocol: rpc
    path: "launch.test_component_position_alignment.test_unified_manager_panel_is_moved_out_when_off"
    description:
      zh: >
          ★ 「统一管理器」关掉 ⇒ **面板 addon 不能留在根目录**（2026-10-06 用户现场）。
          
      en: >
          Public entry test_unified_manager_panel_is_moved_out_when_off of Launch & Panel.
          
  - protocol: rpc
    path: "launch.test_component_position_alignment.test_unified_manager_panel_comes_back_when_on"
    description:
      zh: >
          对照：打开统一管理器 ⇒ 面板回到根目录。
          
      en: >
          Public entry test_unified_manager_panel_comes_back_when_on of Launch & Panel.
          
  - protocol: rpc
    path: "launch.test_component_position_alignment.test_panel_realign_also_happens_after_expand"
    description:
      zh: >
          ★★ 顺序判据（第二处）：`ensure_all` 之后必须**也**再归位一次面板。
          
      en: >
          Public entry test_panel_realign_also_happens_after_expand of Launch & Panel.
          
deps:
  - kind: reference
    to: modecontroller.backend.launch
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.launch
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
