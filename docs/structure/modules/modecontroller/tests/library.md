---
uid: fe35bc6f
id: modecontroller.tests.library
parent: modecontroller.tests
tags: [tests]
name: {zh: "Mod 库", en: "Mod Library"}
description:
  zh: >
      库扫描与布局、角色识别、导入（zip / 长路径 / 去重 / 自动收编）、备份与库保护护栏、辅助 Mod 与服装分类、选中同步。库只读这条硬边界靠这里守着。
      
  en: >
      Library scan and layout, character recognition, import (zip / long paths / dedupe / auto-adopt), backups and library-safety guards, assist-Mod and garment classification, selection sync.
      
revision: f798435c814ec419ff7b12f549ad96436cc3d5ce
updated_at: "2026-12-06T10:52:44.417Z"
fingerprint: f4d90886378e2136ab4ca4fc0f868f32077a080d1c7bd9b077d23e1a92c3adff
source:
  - path: "tests/library/test_archive_check.py"
  - path: "tests/library/test_assist_mods.py"
  - path: "tests/library/test_auto_adopt_manual_mods.py"
  - path: "tests/library/test_character_avatars_download.py"
  - path: "tests/library/test_character_match.py"
  - path: "tests/library/test_character_sync.py"
  - path: "tests/library/test_characters_admin.py"
  - path: "tests/library/test_core.py"
  - path: "tests/library/test_extract_failure_hints.py"
  - path: "tests/library/test_import_archive.py"
  - path: "tests/library/test_import_dedup.py"
  - path: "tests/library/test_import_manual_mods.py"
  - path: "tests/library/test_library_prewarm.py"
  - path: "tests/library/test_library_safeguard.py"
  - path: "tests/library/test_long_path_import.py"
  - path: "tests/library/test_manual_extract_keeps_file.py"
  - path: "tests/library/test_missing_library_prune.py"
  - path: "tests/library/test_mod_backup.py"
  - path: "tests/library/test_mod_classification_ui_and_garment.py"
  - path: "tests/library/test_mod_manage_menu.py"
  - path: "tests/library/test_modlib.py"
  - path: "tests/library/test_mods_master_switch.py"
  - path: "tests/library/test_scan_library_layout.py"
  - path: "tests/library/test_selection_sync_and_reveal.py"
  - path: "tests/library/test_texture_only_group.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.library
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.mods
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
