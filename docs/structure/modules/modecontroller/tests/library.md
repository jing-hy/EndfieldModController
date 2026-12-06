---
uid: b1d15001
id: modecontroller.tests.library
parent: modecontroller.tests
tags: [tests]
name: {zh: "库与解析测试", en: "Library & Parsing Tests"}
description:
  zh: >
      库层的测试：目录布局扫描、ini 解析、角色匹配与别名、辅助 Mod 识别、“名字像依赖”那条判据、把文件已消失的条目剔掉，以及“绝不碰库本身”的护栏。
      
  en: >
      Tests for the library layer: folder layout scanning, ini parsing, character matching and aliases, assist-mod detection, the "looks like a dependency" rule, pruning entries whose files vanished, and the guard that refuses to touch the library itself.
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.983Z"
fingerprint: 8854c84be2426cd3b0886b4b59d014db9de27320dc7c6b83fecd569a4e7ff6c0
source:
  - path: "tests/test_core.py"
    line: 1
    end_line: 139
  - path: "tests/test_scan_library_layout.py"
    line: 1
    end_line: 120
  - path: "tests/test_character_match.py"
    line: 1
    end_line: 157
  - path: "tests/test_library_safeguard.py"
    line: 1
    end_line: 170
apis: []
deps:
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.character
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.activation.stage
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.classify
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.hotkey
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.actions
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.deps-detect
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.launch-env
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.library.user-vars
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: call
    to: modecontroller.backend.activation.manual-import
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
