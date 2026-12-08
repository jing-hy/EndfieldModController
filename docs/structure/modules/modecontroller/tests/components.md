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
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T17:08:10.671Z"
fingerprint: febf9c3ca21054009724b85ea45c4da0e33aae7dd12ba91e74cc598f446a1eb6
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
