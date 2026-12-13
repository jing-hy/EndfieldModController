---
uid: 15d72812
id: modecontroller.backend.config.files
parent: modecontroller.backend.config
tags: [io, safety]
name: {zh: "配置读写原语", en: "Config Read/Write Primitives"}
description:
  zh: >
      配置落盘的三条硬约束：编码容错读（记事本存成 ANSI 不能让程序起不来）、原子写（半截 JSON 会被当成损坏配置再被重置）、损坏文件挪成带时间戳的副本（否则每次启动都重复解析失败）。另有空壳目录扫描，给旧数据根只剩空目录树那条判据用。
      
  en: >
      Three hard rules for persisting config: tolerant decoding (an ANSI save must not stop startup), atomic writes (a half-written JSON is re-read as corrupt and reset), and quarantining a broken file with a timestamp (or every start fails the same way). Also the empty-shell scan used to spot a data root left with only empty folders.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.922Z"
fingerprint: 78f228bab11f7d6fcb837a99caccece307be8e19523810c7b0ba84724d007197
source:
  - path: "endfieldmodcontroller/config_files.py"
    line: 1
    end_line: 79
apis:
  - protocol: rpc
    path: "config_files:read_text"
    description:
      zh: >
          读配置文本（UTF-8 优先、GBK 兜底）
          
      en: >
          Read config text (UTF-8 then GBK)
          
  - protocol: rpc
    path: "config_files:write_text_atomic"
    description:
      zh: >
          原子写（复用唯一实现）
          
      en: >
          Atomic write (one implementation)
          
  - protocol: rpc
    path: "config_files:quarantine"
    description:
      zh: >
          把损坏配置挪成带时间戳的副本
          
      en: >
          Quarantine a broken config with a stamp
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "复用原子写与容错读", en: "Reuses atomic write and read"}
---
