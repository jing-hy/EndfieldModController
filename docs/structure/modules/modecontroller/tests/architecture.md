---
uid: 262d70c8
id: modecontroller.tests.architecture
parent: modecontroller.tests
tags: [tests]
name: {zh: "结构守护与静态体检", en: "Architecture Guards"}
description:
  zh: >
      只看 AST 与文件形态的守护：整洁架构三条红线（领域不摸 OS、依赖单向、编排唯一）、launch/crash 的模块布局与门面导出、未定义名字与前端自由标识符体检、注释与文案一致性。唯一允许断言"源码形态"的组 —— 其余组断言行为与产物。
      
  en: >
      AST/file-shape guards only: the three clean-architecture red lines, launch/crash module layout and facade exports, undefined-name and frontend free-identifier checks, comment/copy consistency. The only group allowed to assert on source text; every other group asserts on behaviour.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.597Z"
fingerprint: 898f1d81d24da58b9293f9482d40abaf615e77534894683ba2a01d303ff73c1b
source:
  - path: "tests/architecture/_frontend_freevars.py"
  - path: "tests/architecture/test_arch_layering.py"
  - path: "tests/architecture/test_audit_comments_copy.py"
  - path: "tests/architecture/test_crash_module_layout.py"
  - path: "tests/architecture/test_frontend_component_imports.py"
  - path: "tests/architecture/test_frontend_freevars.py"
  - path: "tests/architecture/test_frontend_ui_suite.py"
  - path: "tests/architecture/test_launch_module_layout.py"
  - path: "tests/architecture/test_source_contracts_addon_protocol_keys.py"
  - path: "tests/architecture/test_source_contracts_asset_manifest_merge.py"
  - path: "tests/architecture/test_source_contracts_component_labels.py"
  - path: "tests/architecture/test_source_contracts_crash_cause.py"
  - path: "tests/architecture/test_source_contracts_hot_reload_semantics.py"
  - path: "tests/architecture/test_source_contracts_injecttrace.py"
  - path: "tests/architecture/test_source_contracts_launch_dedup.py"
  - path: "tests/architecture/test_source_contracts_launch_order.py"
  - path: "tests/architecture/test_source_contracts_settings_overlay_css.py"
  - path: "tests/architecture/test_source_contracts_store_image_concurrency.py"
  - path: "tests/architecture/test_source_contracts_store_update_message.py"
  - path: "tests/architecture/test_tests_layering.py"
  - path: "tests/architecture/test_undefined_names.py"
  - path: "tests/architecture/test_assets_module_layout.py"
  - path: "tests/architecture/test_config_module_layout.py"
  - path: "tests/architecture/test_dlss5_module_layout.py"
  - path: "tests/architecture/test_gameclean_module_layout.py"
  - path: "tests/architecture/test_net_module_layout.py"
  - path: "tests/architecture/test_reshade_module_layout.py"
  - path: "tests/architecture/test_store_module_layout.py"
apis:
  - protocol: rpc
    path: "architecture.architecture.GLOBALS"
    description:
      zh: >
          GLOBALS
          
      en: >
          GLOBALS
          
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.web
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
