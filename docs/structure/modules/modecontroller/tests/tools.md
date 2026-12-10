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
      
revision: 8fa1c0ae91ef31b2be74f1cf07b32b3cb9ba6cb7
updated_at: "2026-12-10T15:45:08.514Z"
fingerprint: 9b816f6af1fefac00d10427a2bdde45d46b01f4e2383593a60101ff66b3ff656
source:
  - path: "tests/tools/test_addon_hook.py"
  - path: "tests/tools/test_build_release_editions.py"
  - path: "tests/tools/test_exe_trim.py"
  - path: "tests/tools/test_official_candidates.py"
  - path: "tests/tools/test_release_artifact_version.py"
  - path: "tests/tools/test_sync_structure.py"
  - path: "tests/tools/test_upload_release_assets.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.scripts
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
