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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: a22b62ca2e14c51752fba9292a56db95f22489441e8895a350b58864ea937d53
source:
  - path: "tests/library/test_archive_check.py"
    line: 1
    end_line: 92
  - path: "tests/library/test_assist_mods.py"
    line: 1
    end_line: 124
  - path: "tests/library/test_auto_adopt_manual_mods.py"
    line: 1
    end_line: 116
  - path: "tests/library/test_character_avatars_download.py"
    line: 1
    end_line: 99
  - path: "tests/library/test_character_match.py"
    line: 1
    end_line: 204
  - path: "tests/library/test_character_sync.py"
    line: 1
    end_line: 246
  - path: "tests/library/test_characters_admin.py"
    line: 1
    end_line: 158
  - path: "tests/library/test_core.py"
    line: 1
    end_line: 153
  - path: "tests/library/test_extract_failure_hints.py"
    line: 1
    end_line: 83
  - path: "tests/library/test_import_archive.py"
    line: 1
    end_line: 253
  - path: "tests/library/test_import_dedup.py"
    line: 1
    end_line: 58
  - path: "tests/library/test_import_manual_mods.py"
    line: 1
    end_line: 118
  - path: "tests/library/test_library_prewarm.py"
    line: 1
    end_line: 177
  - path: "tests/library/test_library_safeguard.py"
    line: 1
    end_line: 170
  - path: "tests/library/test_long_path_import.py"
    line: 1
    end_line: 149
  - path: "tests/library/test_manual_extract_keeps_file.py"
    line: 1
    end_line: 89
  - path: "tests/library/test_missing_library_prune.py"
    line: 1
    end_line: 241
  - path: "tests/library/test_mod_backup.py"
    line: 1
    end_line: 288
  - path: "tests/library/test_mod_classification_ui_and_garment.py"
    line: 1
    end_line: 106
  - path: "tests/library/test_mod_manage_menu.py"
    line: 1
    end_line: 303
  - path: "tests/library/test_modlib.py"
    line: 1
    end_line: 71
  - path: "tests/library/test_mods_master_switch.py"
    line: 1
    end_line: 102
  - path: "tests/library/test_scan_library_layout.py"
    line: 1
    end_line: 120
  - path: "tests/library/test_selection_sync_and_reveal.py"
    line: 1
    end_line: 238
  - path: "tests/library/test_texture_only_group.py"
    line: 1
    end_line: 81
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
