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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.906Z"
fingerprint: ccfc4d13b87574f19f9144ccb36147887347d34bfd5d853f81f5e8a0ecd75f95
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
apis:
  - protocol: rpc
    path: "downloads.test_download_center.api"
    description:
      zh: >
          api 的对外入口。
          
      en: >
          Public entry api of Downloads.
          
  - protocol: rpc
    path: "downloads.test_download_center.test_active_statuses_are_the_only_definition"
    description:
      zh: >
          「还在跑」的状态集合**只有这一份**（以前 api 里硬编码了两遍，漏一处就出 bug）。
          
      en: >
          Public entry test_active_statuses_are_the_only_definition of Downloads.
          
  - protocol: rpc
    path: "downloads.test_download_center.test_mod_task_normalises_items_and_totals"
    description:
      zh: >
          test_mod_task_normalises_items_and_totals 的对外入口。
          
      en: >
          Public entry test_mod_task_normalises_items_and_totals of Downloads.
          
  - protocol: rpc
    path: "downloads.test_download_center.test_finished_mod_task_reads_as_complete"
    description:
      zh: >
          test_finished_mod_task_reads_as_complete 的对外入口。
          
      en: >
          Public entry test_finished_mod_task_reads_as_complete of Downloads.
          
  - protocol: rpc
    path: "downloads.test_download_center.test_empty_queue_is_idle_not_broken"
    description:
      zh: >
          test_empty_queue_is_idle_not_broken 的对外入口。
          
      en: >
          Public entry test_empty_queue_is_idle_not_broken of Downloads.
          
  - protocol: rpc
    path: "downloads.test_download_center.test_dep_task_is_none_when_there_is_no_such_task"
    description:
      zh: >
          test_dep_task_is_none_when_there_is_no_such_task 的对外入口。
          
      en: >
          Public entry test_dep_task_is_none_when_there_is_no_such_task of Downloads.
          
deps:
  - kind: reference
    to: modecontroller.backend.bundle
    label: {zh: "测试覆盖", en: "Covered by tests"}
  - kind: reference
    to: modecontroller.backend.api.download
    label: {zh: "测试覆盖", en: "Covered by tests"}
---
