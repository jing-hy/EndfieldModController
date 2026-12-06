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
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.405Z"
fingerprint: e63cc2f3cd3da386db66d980b3134016e33001039c48673ef7e92a70646577ff
source:
  - path: "tests/architecture/_frontend_freevars.py"
  - path: "tests/architecture/test_arch_layering.py"
  - path: "tests/architecture/test_audit_comments_copy.py"
  - path: "tests/architecture/test_crash_module_layout.py"
  - path: "tests/architecture/test_frontend_freevars.py"
  - path: "tests/architecture/test_launch_module_layout.py"
  - path: "tests/architecture/test_undefined_names.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.web
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
