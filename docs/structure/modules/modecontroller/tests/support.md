---
uid: c7d4c4fc
id: modecontroller.tests.support
parent: modecontroller.tests
tags: [tests]
name: {zh: "测试辅助", en: "Test Support"}
description:
  zh: >
      测试辅助代码（不是用例）：假端口套件按 usecases 的 Protocol 生成整组桩（默认值按返回注解推导、记录调用、可关键字覆盖），让领域层测试注入假端口而不 monkeypatch 真实实现。规范见 CONTRIBUTING.md §二「测试规范」第 5 条。
      
  en: >
      Test support (not cases): a fake-port kit that builds a full set of stubs from the usecases Protocols (annotation-derived defaults, call recording, keyword overrides) so domain tests inject fakes instead of monkeypatching real implementations.
      
revision: 543c677090f4b44ea71ce3f21c4fadf98b92af8d
updated_at: "2026-12-07T14:36:21.437Z"
fingerprint: 379212742b72a5429bef5cb5f2e68b2afab0bae66a64ce45b881fb150fe85bb6
source:
  - path: "tests/support/fakes.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "供领域测试使用", en: "Used by domain tests"}
---
