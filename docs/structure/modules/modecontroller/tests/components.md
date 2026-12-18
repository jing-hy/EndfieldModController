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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.266Z"
fingerprint: 20fd455c34a9bcdff320bdbb7f5e3e0b038d7176a578f5c5793778cd4f94f7c4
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
apis:
  - protocol: rpc
    path: "components.test_asset_expand_idempotent.env"
    description:
      zh: >
          env 的对外入口。
          
      en: >
          Public entry env of Components & Assets.
          
  - protocol: rpc
    path: "components.test_asset_expand_idempotent.test_second_round_does_not_redecompress"
    description:
      zh: >
          ★★ 第二轮必须是 `present`（跳过），不能被强制重解压。
          
      en: >
          Public entry test_second_round_does_not_redecompress of Components & Assets.
          
  - protocol: rpc
    path: "components.test_asset_expand_idempotent.test_explicit_force_still_forces"
    description:
      zh: >
          ★ 反向对照：依赖页「一键更新全部组件」传 `force=True` ⇒ 照旧强制重解。
          
      en: >
          Public entry test_explicit_force_still_forces of Components & Assets.
          
  - protocol: rpc
    path: "components.test_asset_expand_idempotent.test_source_no_longer_multiplies_by_fixed_items"
    description:
      zh: >
          ★ 静态判据：不许再出现 `force=force or bool(fixed_items)` 那种写法。
          
      en: >
          Public entry test_source_no_longer_multiplies_by_fixed_items of Components & Assets.
          
  - protocol: rpc
    path: "components.test_asset_fetch_fallback.test_fetch_bundle_prefers_web_route"
    description:
      zh: >
          网页路线能拿到 release 时，**不允许**再去打 API（API 额度用尽正是那台机器卡死的点）。
          
      en: >
          Public entry test_fetch_bundle_prefers_web_route of Components & Assets.
          
  - protocol: rpc
    path: "components.test_asset_fetch_fallback.test_fetch_bundle_falls_back_to_api_when_web_fails"
    description:
      zh: >
          网页路线不通 → 回退 API（而不是直接放弃）。
          
      en: >
          Public entry test_fetch_bundle_falls_back_to_api_when_web_fails of Components & Assets.
          
deps:
  - kind: reference
    to: modecontroller.backend.bundle
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.selfcheck
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.deps
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
