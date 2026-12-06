---
uid: b1d0c007
id: modecontroller.backend.api.settings
parent: modecontroller.backend.api
tags: [api, settings]
name: {zh: "设置与开关", en: "Settings & Switches"}
description:
  zh: >
      设置页碰到的所有开关与路径：热键接管、DLSS5 / 组件 addon / Poser 开关、Mod 备份开关与目录选择、下载加速设置、路径选择器，以及各种“在资源管理器里打开”。
      
  en: >
      Every toggle and path the settings page touches: hotkey takeover, DLSS5 / component add-on / Poser switches, mod-backup switch and directory picker, download acceleration settings, path choosers and the open-in-explorer entries.
      
revision: 3ea61882e2dd58c08c4a116f03f3bd4f66819eff
updated_at: "2026-12-06T02:04:58.113Z"
fingerprint: ded49869cb051ac40881861ea7b7173b562ae98df9394e67465f541a4a83b883
source:
  - path: "endfieldmodcontroller/api.py"
    line: 621
    end_line: 4459
  - path: "endfieldmodcontroller/api.py"
    line: 3471
    end_line: 10677
  - path: "endfieldmodcontroller/api.py"
    line: 4810
    end_line: 15747
apis:
  - protocol: rpc
    path: "set_hotkey_takeover"
    description:
      zh: >
          开关“整合 Mod 快捷键”（有闸门：证不了面板已部署就拒绍锁键）。
          
      en: >
          Turn hotkey takeover on/off (gated: refuses to lock keys when the panel cannot be proven deployed).
          
  - protocol: rpc
    path: "set_component_addon"
    description:
      zh: >
          开关一个可选 addon 组件（显卡不支持 DLSS5 时会被拒并说明）。
          
      en: >
          Enable/disable an optional add-on component (rejects DLSS5 on unsupported GPUs).
          
  - protocol: rpc
    path: "set_mod_backup_dir"
    description:
      zh: >
          选择/清空 Mod 备份目录（会拒绝与 Mod 库重叠的位置）。
          
      en: >
          Pick / clear the mod backup directory (rejects a directory overlapping the library).
          
  - protocol: rpc
    path: "get_download_settings"
    description:
      zh: >
          读下载设置：加速、线路策略、GitHub 镜像表（每条带上次实测速度）。
          
      en: >
          Read download settings: boost, line mode, and the GitHub mirror table (each row with its last measured speed).
          
  - protocol: rpc
    path: "choose_path"
    description:
      zh: >
          系统目录选择器，所有要填路径的地方都用它。
          
      en: >
          Native folder picker, used wherever a path is configured.
          
  - protocol: rpc
    path: "open_path"
    description:
      zh: >
          在资源管理器里打开一个路径（限白名单根目录，拒绍直接执行文件）。
          
      en: >
          Open a path in Explorer (whitelisted roots, refuses to execute files).
          
  - protocol: rpc
    path: "set_download_mirror"
    description:
      zh: >
          选一条 GitHub 镜像源（空串=自动，direct=仅直连）；立即生效并落配置。
          
      en: >
          Pick one GitHub mirror (empty = auto, direct = direct only); applies immediately and persists.
          
deps:
  - kind: call
    to: modecontroller.backend.config
    label: {zh: "落盘配置", en: "Persists config"}
---
