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
      
revision: 193cf88231ac4ae15456380727a9760696d86823
updated_at: "2026-12-06T16:00:50.797Z"
fingerprint: ea42276a35ffc169c35eb13b551102bf7da47e63c46e4baeba50325042074bd6
source:
  - path: "tests/support/fakes.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "供领域测试使用", en: "Used by domain tests"}
---
