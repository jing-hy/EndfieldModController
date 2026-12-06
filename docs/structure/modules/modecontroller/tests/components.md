---
uid: 2eb29451
id: modecontroller.tests.components
parent: modecontroller.tests
tags: [tests]
name: {zh: "内置组件与资产", en: "Components & Assets"}
description:
  zh: >
      内置组件清单与安装、随包资产展开与基线、版本表、离线依赖包、PE 依赖、XXMI / RabbitFX 更新跟随。受管组件的 staging 三份平行白名单由这里钉住。
      
  en: >
      Builtin component manifest and install, bundled asset expansion and baselines, version tables, offline dependency bundles, PE deps, XXMI / RabbitFX update following.
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.422Z"
fingerprint: 604a592bbfc81181af638abd92b96d54d0004d16570b6c7bbb0ff1fc64631f44
source:
  - path: "tests/components/test_asset_expand_idempotent.py"
  - path: "tests/components/test_asset_fetch_fallback.py"
  - path: "tests/components/test_asset_group_fallback.py"
  - path: "tests/components/test_asset_manifest_merge.py"
  - path: "tests/components/test_asset_report_parked.py"
  - path: "tests/components/test_assets_bundle_import.py"
  - path: "tests/components/test_check_component_versions.py"
  - path: "tests/components/test_check_component_versions_characters.py"
  - path: "tests/components/test_check_updates_builtin.py"
  - path: "tests/components/test_component_registry.py"
  - path: "tests/components/test_component_toggle_log_labels.py"
  - path: "tests/components/test_component_version_table.py"
  - path: "tests/components/test_dep_progress_bytes.py"
  - path: "tests/components/test_dependencies.py"
  - path: "tests/components/test_offline_deps.py"
  - path: "tests/components/test_pedeps.py"
  - path: "tests/components/test_rabbitfx_update.py"
  - path: "tests/components/test_runtime_deps.py"
  - path: "tests/components/test_vc_runtime.py"
  - path: "tests/components/test_xxmi_update_follows_user.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.components
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.selfcheck
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.deps
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
