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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.592Z"
fingerprint: efe2d8bc621146ad6efb9131a2dcb824a788ac1d6aa7282941ca38bb33dcb99c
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
