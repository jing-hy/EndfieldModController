---
uid: 3d6756ce
id: modecontroller.tests.activation
parent: modecontroller.tests
tags: [tests]
name: {zh: "激活与中转", en: "Activation & Staging"}
description:
  zh: >
      选择解析与同角色互斥、依赖按需激活、staging 生成与清理、冲突解决。生成出来的 controller.ini 对不对，看这一组。
      
  en: >
      Selection resolution and same-character exclusivity, on-demand dependency activation, staging generation and cleanup, conflict resolution.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.989Z"
fingerprint: 4a9f60e47fcf6560780de914c42148221af56ab2f2a94c97b4af2361cb16a784
source:
  - path: "tests/activation/test_activation.py"
  - path: "tests/activation/test_conflict_resolve.py"
  - path: "tests/activation/test_dependency_activation.py"
  - path: "tests/activation/test_dependency_package_detection.py"
  - path: "tests/activation/test_staging_integrity.py"
apis:
  - protocol: rpc
    path: "activation.activation._Env_ActivationTests"
    description:
      zh: >
          _Env_ActivationTests
          
      en: >
          _Env_ActivationTests
          
deps:
  - kind: reference
    to: modecontroller.backend.activation
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.inject-guard
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
