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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.619Z"
fingerprint: fb5c31eba3adb530a67420f91b941827ba579523c0834f3adc6ad652655e60bc
source:
  - path: "tests/tools/test_addon_hook.py"
  - path: "tests/tools/test_build_release_editions.py"
  - path: "tests/tools/test_exe_trim.py"
  - path: "tests/tools/test_official_candidates.py"
  - path: "tests/tools/test_release_artifact_version.py"
  - path: "tests/tools/test_sync_structure.py"
  - path: "tests/tools/test_upload_release_assets.py"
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
