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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 2386a61c64f3b8f574d7c93e47abd9c79122aabf3911e7ee5111ee3414deb70e
source:
  - path: "tests/launch/test_component_position_alignment.py"
    line: 1
    end_line: 256
  - path: "tests/launch/test_controller_ini_lint.py"
    line: 1
    end_line: 106
  - path: "tests/launch/test_e2e_offline.py"
    line: 1
    end_line: 139
  - path: "tests/launch/test_firstperson_defaults.py"
    line: 1
    end_line: 187
  - path: "tests/launch/test_firstperson_sync.py"
    line: 1
    end_line: 48
  - path: "tests/launch/test_game_dir_subdir_injections.py"
    line: 1
    end_line: 140
  - path: "tests/launch/test_hot_reload.py"
    line: 1
    end_line: 110
  - path: "tests/launch/test_hot_reload_semantics.py"
    line: 1
    end_line: 151
  - path: "tests/launch/test_hotkey_lock_guard.py"
    line: 1
    end_line: 129
  - path: "tests/launch/test_hotkey_panel.py"
    line: 1
    end_line: 1088
  - path: "tests/launch/test_injection_switches.py"
    line: 1
    end_line: 373
  - path: "tests/launch/test_injector_backup_externalized.py"
    line: 1
    end_line: 182
  - path: "tests/launch/test_injecttrace.py"
    line: 1
    end_line: 312
  - path: "tests/launch/test_launch_dedup.py"
    line: 1
    end_line: 44
  - path: "tests/launch/test_launch_missing_modules.py"
    line: 1
    end_line: 97
  - path: "tests/launch/test_launch_pure_helpers.py"
    line: 1
    end_line: 130
  - path: "tests/launch/test_launch_stability_guards.py"
    line: 1
    end_line: 108
  - path: "tests/launch/test_launch_stage_progress.py"
    line: 1
    end_line: 76
  - path: "tests/launch/test_launcher_api.py"
    line: 1
    end_line: 355
  - path: "tests/launch/test_locked_hotkey.py"
    line: 1
    end_line: 62
  - path: "tests/launch/test_minimal_injection.py"
    line: 1
    end_line: 138
  - path: "tests/launch/test_overlay_api.py"
    line: 1
    end_line: 350
  - path: "tests/launch/test_overlay_gate.py"
    line: 1
    end_line: 238
  - path: "tests/launch/test_overlay_host.py"
    line: 1
    end_line: 81
  - path: "tests/launch/test_overlay_html_path.py"
    line: 1
    end_line: 66
  - path: "tests/launch/test_overlay_window_move.py"
    line: 1
    end_line: 154
  - path: "tests/launch/test_panel_model.py"
    line: 1
    end_line: 244
  - path: "tests/launch/test_startup_no_network.py"
    line: 1
    end_line: 119
  - path: "tests/launch/test_launch_staging_consistency.py"
    line: 1
    end_line: 117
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
