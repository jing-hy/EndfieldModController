---
uid: ce661eb3
id: modecontroller.tests.downloads
parent: modecontroller.tests
tags: [tests]
name: {zh: "下载", en: "Downloads"}
description:
  zh: >
      多线下载器（探测 / 线路排序 / 分片 / 进度 / 暂停 / 取消 / 锁）、下载中心、Mod 下载任务。这条链路是文件 IO 密集型，只能串行跑。
      
  en: >
      Multi-line downloader (probe / line ordering / pieces / progress / pause / cancel / lock), download center, Mod download tasks. IO-heavy, so always run serially.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.608Z"
fingerprint: f69c325009d763cf8cb706cdbd56b697c70d929ebfd12d83299c8f29f9b6efcc
source:
  - path: "tests/downloads/test_download_center.py"
  - path: "tests/downloads/test_download_mirror.py"
  - path: "tests/downloads/test_download_pause.py"
  - path: "tests/downloads/test_download_retire_old.py"
  - path: "tests/downloads/test_download_speed_card.py"
  - path: "tests/downloads/test_download_stall_fixes.py"
  - path: "tests/downloads/test_downloads_keep_done.py"
  - path: "tests/downloads/test_fastnet_direct_slow.py"
  - path: "tests/downloads/test_fastnet_download_lock.py"
  - path: "tests/downloads/test_fastnet_lines.py"
  - path: "tests/downloads/test_fastnet_parallel_defaults.py"
  - path: "tests/downloads/test_fastnet_payload_guard.py"
  - path: "tests/downloads/test_fastnet_pcl_rules.py"
  - path: "tests/downloads/test_fastnet_progress_honesty.py"
  - path: "tests/downloads/test_fastnet_upsell_guard.py"
  - path: "tests/downloads/test_line_ordering.py"
  - path: "tests/downloads/test_mod_download.py"
  - path: "tests/downloads/test_multi_line_download.py"
  - path: "tests/downloads/test_pause_semantics.py"
  - path: "tests/downloads/test_probe_deadline.py"
  - path: "tests/downloads/test_progress_completion_aligned.py"
  - path: "tests/downloads/test_progress_monotonic.py"
  - path: "tests/downloads/test_slow_line_parallel.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.components
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.download
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
