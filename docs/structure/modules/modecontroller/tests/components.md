---
uid: b1d15006
id: modecontroller.tests.components
parent: modecontroller.tests
tags: [tests]
name: {zh: "下载与更新测试", en: "Fetch & Update Tests"}
description:
  zh: >
      下载/安装/更新的测试：依赖清单与安装器、内置组件、基线修复、资产拉取回退、多线下载的记账、程序自更新（含“残留载荷”那种情形），以及 API 不通时的网页回退。
      
  en: >
      Tests for fetching, installing and updating things: the dependency manifest and installer, built-in components, baseline repair, asset-fetch fallbacks, multi-line download bookkeeping, self-update including the stale-payload case, and the web fallback when the API is unreachable.
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.979Z"
fingerprint: d32de68f55d1ec8f2ccc7f0b4a335268b24245eec908e9bc406c8556d364b384
source:
  - path: "tests/test_dependencies.py"
    line: 1
    end_line: 103
  - path: "tests/test_runtime_deps.py"
    line: 1
    end_line: 215
  - path: "tests/test_selfupdate_stale.py"
    line: 1
    end_line: 117
  - path: "tests/test_asset_fetch_fallback.py"
    line: 1
    end_line: 122
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.upkeep.self-update
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.components.manifest
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.components.install
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.components.builtin
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.components.assets-ensure
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.components.download
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.config.version
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
