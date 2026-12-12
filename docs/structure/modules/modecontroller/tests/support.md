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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:22:33.381Z"
fingerprint: 5d2c73265a6eba35837ee2eb79803da8cc8a9e7789fd7149d78189ecb48e8611
source:
  - path: "tests/support/fakes.py"
apis:
  - protocol: rpc
    path: "support.support._Recorder"
    description:
      zh: >
          _Recorder
          
      en: >
          _Recorder
          
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "供领域测试使用", en: "Used by domain tests"}
---
