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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.944Z"
fingerprint: 28f3cc20156d89571fad4c5f2a9dce7edee357e83ad1b6e3e5248a3ddf17b8d6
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
apis:
  - protocol: rpc
    path: "library.test_archive_check.test_good_zip_passes"
    description:
      zh: >
          test_good_zip_passes 的对外入口。
          
      en: >
          Public entry test_good_zip_passes of Mod Library.
          
  - protocol: rpc
    path: "library.test_archive_check.test_crc_corruption_is_detected_with_entry_name"
    description:
      zh: >
          把**文件数据区**改一个字节 → 中央目录仍然完好，`testzip()` 应报 CRC 错。
          
      en: >
          Public entry test_crc_corruption_is_detected_with_entry_name of Mod Library.
          
  - protocol: rpc
    path: "library.test_archive_check.test_truncated_zip_is_rejected"
    description:
      zh: >
          半截包（下到一半/传到一半）要被拦住，而不是等解压时炸。
          
      en: >
          Public entry test_truncated_zip_is_rejected of Mod Library.
          
  - protocol: rpc
    path: "library.test_archive_check.test_empty_file_is_rejected"
    description:
      zh: >
          test_empty_file_is_rejected 的对外入口。
          
      en: >
          Public entry test_empty_file_is_rejected of Mod Library.
          
  - protocol: rpc
    path: "library.test_archive_check.test_missing_file_is_rejected"
    description:
      zh: >
          test_missing_file_is_rejected 的对外入口。
          
      en: >
          Public entry test_missing_file_is_rejected of Mod Library.
          
  - protocol: rpc
    path: "library.test_archive_check.test_7z_header_mismatch_is_rejected"
    description:
      zh: >
          7z/rar 只做文件头粗检；头不对（多半没下完）要拦住。
          
      en: >
          Public entry test_7z_header_mismatch_is_rejected of Mod Library.
          
deps:
  - kind: reference
    to: modecontroller.backend.library
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.mods
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
