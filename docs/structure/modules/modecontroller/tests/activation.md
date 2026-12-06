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
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.418Z"
fingerprint: a5c449bbc773492d2edf0ea055356ac33defd1ffde810b58e2d512edd6d3c1ab
source:
  - path: "tests/activation/test_activation.py"
  - path: "tests/activation/test_conflict_resolve.py"
  - path: "tests/activation/test_dependency_activation.py"
  - path: "tests/activation/test_dependency_package_detection.py"
  - path: "tests/activation/test_staging_integrity.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.activation
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.inject-guard
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
