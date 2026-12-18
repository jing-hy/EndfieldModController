---
uid: a7c3f1b9
id: modecontroller.backend.config.usecases.staging
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "中转目录跟随生效 EFMI", en: "Staging Follows Effective EFMI"}
description:
  zh: >
      中转 Mod 目录 = 本次真正生效那个 EFMI 的 Mods —— 唯一判据。开内置就用内置那份、用外部就跟 importer_folder；两边只要不是一个目录，控制器铺的 Mod 游戏就读不到（2026-12-13 现场：开内置但中转钉在外部，Mod 一个都不显示）。用户旧值直接覆盖，撞 Mod 库或找不到生效 EFMI 就拦住启动。
      
  en: >
      The staging Mods directory must equal the Mods of whichever EFMI actually launches: built-in when the built-in switch is on, otherwise the one the XXMI config's importer_folder points at. If they differ, mods staged by the controller are never read by the game. Old user values are overwritten; overlap with the Mod library or an unknown EFMI blocks launch.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.668Z"
fingerprint: b7fa64556574f1720a5d33670b4e32888a196d36dab01d366704d5834d785051
source:
  - path: "endfieldmodcontroller/usecases/config/staging.py"
    line: 1
    end_line: 202
apis:
  - protocol: rpc
    path: "config.usecases.staging:effective_efmi_dir"
    description:
      zh: >
          本次生效的 EFMI 根目录
          
      en: >
          EFMI root actually in effect
          
  - protocol: rpc
    path: "config.usecases.staging:effective_staging_dir"
    description:
      zh: >
          该用的中转目录
          
      en: >
          Staging dir it should be
          
  - protocol: rpc
    path: "config.usecases.staging:align_staging"
    description:
      zh: >
          对齐中转目录（可拒绝）
          
      en: >
          Align staging (may refuse)
          
  - protocol: rpc
    path: "config.usecases.staging:mismatch_reason"
    description:
      zh: >
          不一致的原因文案
          
      en: >
          Why they do not match
          
  - protocol: rpc
    path: "config.usecases.staging:staging_auto_value"
    description:
      zh: >
          界面该显示的中转目录
          
      en: >
          Staging value for the UI
          
deps:
  - kind: reference
    to: modecontroller.backend.messages.runtime
    label: {zh: "对齐/拦截文案", en: "Alignment copy"}
  - kind: call
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "经端口问磁盘与 XXMI 布局", en: "Asks ports for disk and layout"}
---
