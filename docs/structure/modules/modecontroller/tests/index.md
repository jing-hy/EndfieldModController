---
uid: b1c0a004
id: modecontroller.tests
parent: modecontroller
tags: [tests, quality]
name: {zh: "测试套件", en: "Test Suite"}
description:
  zh: >
      tests/ 下 228 个离线单测（pytest，一律串行）按被测对象分成 16 组：路径一律打到 tmp_path，不联网、不碰真实游戏目录与 runtime。分组与归属规则见 docs/dev/测试分组.md；跑法 python scripts/run_tests.py（--changed 日常 / --group 单组 / tests --serial 交付前）。
      
  en: >
      228 offline pytest files under tests/, grouped by subject under test (16 groups): every path is patched to tmp_path, no network, no touching the real game dir or runtime. Grouping rules: docs/dev/测试分组.md; run scripts/run_tests.py (--changed daily / --group one group / tests --serial before delivery).
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: d20571f69c805ea5a61fa80bc3b3397970f726ab487c725bc1178d0a3611984d
source:
  - path: "pytest.ini"
    line: 1
    end_line: 19
  - path: "tests/conftest.py"
    line: 1
    end_line: 72
  - path: "docs/dev/测试分组.md"
    line: 1
    end_line: 335
deps:
  - kind: reference
    to: modecontroller.backend
    label: {zh: "离线单测", en: "Offline unit tests"}
---
