---
uid: b1d1000d
id: modecontroller.backend.game.game-original
parent: modecontroller.backend.game
tags: [baseline, integrity]
name: {zh: "游戏原版基线", en: "Game Original Baseline"}
description:
  zh: >
      以官方接口为唯一真源的游戏文件完整性模块：GET /api/game/get_latest 拉官方基线（版本 + game_files_md5 + 单文件下载基址），对候选文件发 HEAD 比大小生成修复计划（官方有则下载补回、官方无则移走），启动前只做离线的锚点比对。本地备份副本（files/ + manifest.json）已废弃。
      
  en: >
      Game-file integrity with the official API as the single source of truth: pull the official baseline (version, game_files_md5, per-file download base) from GET /api/game/get_latest, HEAD each candidate to plan repairs (download when official has it, remove when it does not), and do an offline anchor check before launch. Local backup copies are deprecated.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.231Z"
fingerprint: defe23780dfdb749c5dd4cc57557dfd8a03a48cf8023156ab27410dd33d015ca
source:
  - path: "endfieldmodcontroller/game_original.py"
    line: 417
    end_line: 473
  - path: "endfieldmodcontroller/game_original.py"
    line: 514
    end_line: 557
  - path: "endfieldmodcontroller/game_original.py"
    line: 560
    end_line: 603
  - path: "endfieldmodcontroller/game_original.py"
    line: 735
    end_line: 800
  - path: "endfieldmodcontroller/game_original.py"
    line: 876
    end_line: 1032
  - path: "endfieldmodcontroller/game_original.py"
    line: 1035
    end_line: 1071
  - path: "endfieldmodcontroller/game_original.py"
    line: 1074
    end_line: 1097
apis:
  - protocol: rpc
    path: "game_original.fetch_official"
    description:
      zh: >
          请求官方 get_latest 并写入 official.json（免鉴权）
          
      en: >
          Fetch official get_latest and write official.json (no auth)
          
  - protocol: rpc
    path: "game_original.plan_repair"
    description:
      zh: >
          官方核对：HEAD 比大小出 need_download / need_remove；audit 命中官方大小一致的文件会被过滤掉
          
      en: >
          Official check: HEAD sizes into need_download / need_remove, filtering audit false positives
          
  - protocol: rpc
    path: "game_original.download_official_file"
    description:
      zh: >
          按 file_path/{相对路径} 下载单文件，校验大小后原子替换
          
      en: >
          Download one file via file_path/{rel}, verify size, atomic replace
          
  - protocol: rpc
    path: "game_original.purge_legacy_backup"
    description:
      zh: >
          删除旧的本地备份副本（files/ + manifest.json），保留 official.json
          
      en: >
          Delete legacy local copies (files/ + manifest.json), keeping official.json
          
  - protocol: rpc
    path: "game_original.preflight"
    description:
      zh: >
          启动前只读核对：离线比较 game_files md5 与官方基线（不联网、不写盘）
          
      en: >
          Read-only pre-launch check: compare game_files md5 with the official baseline (offline)
          
  - protocol: rpc
    path: "game_original.status"
    description:
      zh: >
          设置页/诊断包一眼状态（官方版本、锚点是否一致、是否还有旧副本）
          
      en: >
          One-glance status for settings and diagnostics
          
  - protocol: rpc
    path: "game_original.import_official"
    description:
      zh: >
          导入外部官方清单 JSON（旧接口，保留兼容）
          
      en: >
          Import an external official manifest (legacy, kept for compatibility)
          
deps:
  - kind: reference
    to: modecontroller.backend.game.clean.usecases.clean
    label: {zh: "净化用它还原原版", en: "Cleaning restores via it"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "一次性迁移填注入方式", en: "Migration fills injection mode"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.scan
    label: {zh: "调用其函数", en: "Calls its functions"}
---

以官方接口为唯一真源（2026-12-04 起）。

- 官方基线：`GET https://launcher.hypergryph.com/api/game/get_latest?appcode=6LL0KJuqHBVz33WK&channel=1&sub_channel=1&version=<本地版本>`，响应里的 `pkg.game_files_md5` 是版本锚点、`pkg.file_path` 是单文件下载基址。
- 单文件下载：`{file_path}/{游戏内相对路径}`，免鉴权、支持 HEAD 与 Range；实测下载内容与本地原版逐字节一致。
- 候选清单：我们可能覆盖的系统模块（d3dcompiler_47 / vulkan-1 / nvngx_dlss 系列 / sl.*.dll / CefView 两份），外加从 assets 扫到的 dll 名。
- 双向判定：官方有但本地缺/大小不符 ⇒ 下载；官方没有但本地有（如根目录 vulkan-1.dll）⇒ 移走。
- 本地备份副本（`files/` + `manifest.json`）已废弃；`preflight` 不再采集/刷新，只做离线锚点比对。
