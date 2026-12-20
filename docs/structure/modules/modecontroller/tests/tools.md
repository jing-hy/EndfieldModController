---
uid: a5ed2e06
id: modecontroller.tests.tools
parent: modecontroller.tests
tags: [tests]
name: {zh: "构建与发布脚本", en: "Build & Release Scripts"}
description:
  zh: >
      构建与发布链路、版本号推进、附件上传、结构树同步、addon 编译外壳（编译器不在就 skip）。发布闸的判据在这里被钉住。
      
  en: >
      Build and release pipeline, version bumping, asset upload, structure sync, addon build shell (skipped when no compiler).
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f8df2f24fc25bda841803665dae720fce3bba3178bffb714e52631594b6950d5
source:
  - path: "tests/tools/test_addon_hook.py"
    line: 1
    end_line: 58
  - path: "tests/tools/test_build_release_editions.py"
    line: 1
    end_line: 42
  - path: "tests/tools/test_exe_trim.py"
    line: 1
    end_line: 99
  - path: "tests/tools/test_official_candidates.py"
    line: 1
    end_line: 167
  - path: "tests/tools/test_release_artifact_version.py"
    line: 1
    end_line: 76
  - path: "tests/tools/test_sync_structure.py"
    line: 1
    end_line: 56
  - path: "tests/tools/test_upload_release_assets.py"
    line: 1
    end_line: 90
apis:
  - protocol: rpc
    path: "tools.tools._Env_AddonHookTests"
    description:
      zh: >
          _Env_AddonHookTests
          
      en: >
          _Env_AddonHookTests
          
deps:
  - kind: reference
    to: modecontroller.scripts
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
