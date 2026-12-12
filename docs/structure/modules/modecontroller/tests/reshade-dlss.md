---
uid: 5354521c
id: modecontroller.tests.reshade-dlss
parent: modecontroller.tests
tags: [tests]
name: {zh: "图形栈插件", en: "ReShade & DLSS"}
description:
  zh: >
      ReShade 部署与 ini 稳定、DLSS5 / DLSS NR 资产与预设、Streamline、EFMI loader、乳摇与摆姿。第三方本体一律不动，这里是"怎么摆放"的判据。
      
  en: >
      ReShade deployment and ini stability, DLSS5 / DLSS NR assets and presets, Streamline, EFMI loader, SecondaryMotion and Poser. Third-party bodies stay untouched.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.614Z"
fingerprint: b1b3e867d525442e77c2a576dd4d7e3a6d9239924d90f362d0c12cf5098ada35
source:
  - path: "tests/reshade-dlss/test_dlss5_nrstyle.py"
  - path: "tests/reshade-dlss/test_dlss5_preset_and_game_dir.py"
  - path: "tests/reshade-dlss/test_dlss5_preset_mv_provider.py"
  - path: "tests/reshade-dlss/test_dlss5_preset_technique_path.py"
  - path: "tests/reshade-dlss/test_dlss5_shader_assets.py"
  - path: "tests/reshade-dlss/test_dlssnr_variant.py"
  - path: "tests/reshade-dlss/test_dlssnr_variant_marker.py"
  - path: "tests/reshade-dlss/test_efmi_importer_folder.py"
  - path: "tests/reshade-dlss/test_efmi_loader_deploy.py"
  - path: "tests/reshade-dlss/test_efmi_loader_external_folder.py"
  - path: "tests/reshade-dlss/test_efmi_loader_validation.py"
  - path: "tests/reshade-dlss/test_gpu_dlss5_defaults.py"
  - path: "tests/reshade-dlss/test_jiggle_efmi.py"
  - path: "tests/reshade-dlss/test_no_duplicate_neural_addons.py"
  - path: "tests/reshade-dlss/test_nr_autostart.py"
  - path: "tests/reshade-dlss/test_nr_engine_swap.py"
  - path: "tests/reshade-dlss/test_nr_firstperson_split.py"
  - path: "tests/reshade-dlss/test_nr_frames_judgement.py"
  - path: "tests/reshade-dlss/test_poser.py"
  - path: "tests/reshade-dlss/test_poser_log_prompt.py"
  - path: "tests/reshade-dlss/test_reshade_disabled_master_switch.py"
  - path: "tests/reshade-dlss/test_reshade_download.py"
  - path: "tests/reshade-dlss/test_reshade_ini_stability.py"
  - path: "tests/reshade-dlss/test_reshade_integration.py"
  - path: "tests/reshade-dlss/test_reshade_language.py"
  - path: "tests/reshade-dlss/test_sbm_data_root.py"
  - path: "tests/reshade-dlss/test_sbm_data_sync.py"
  - path: "tests/reshade-dlss/test_sbm_plugin_sync.py"
  - path: "tests/reshade-dlss/test_sbm_version_and_update_dedup.py"
  - path: "tests/reshade-dlss/test_streamline_manifest.py"
  - path: "tests/reshade-dlss/test_streamline_upgrade.py"
apis:
  - protocol: rpc
    path: "reshade-dlss.reshade-dlss._Env_NrStyleTests"
    description:
      zh: >
          _Env_NrStyleTests
          
      en: >
          _Env_NrStyleTests
          
deps:
  - kind: reference
    to: modecontroller.backend.components
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.game
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
