---
uid: c7a1d013
id: modecontroller.backend.gameclean.usecases.paths
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "纯路径推导", en: "Pure Path Derivation"}
description:
  zh: >
      备份清单里的相对路径怎么标（子目录必须带目录名）、备份区落在哪、清单与 files 目录在哪。没有一句 IO，方便单测。
      
  en: >
      How a manifest relative path is labelled (sub-directories keep their name), where the backup area lives, where the manifest and files folder are. No IO at all.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.742Z"
fingerprint: 5d1838fd46f8e0eafcb52a8ddea4d7e6f43df26c1619def6be1bdc994cccb20d
source:
  - path: "endfieldmodcontroller/usecases/gameclean/paths.py"
    line: 1
    end_line: 44
apis:
  - protocol: rpc
    path: "gameclean.paths.normalize_relative"
    description:
      zh: >
          基线清单 / 备份清单里的相对路径统一成 `/` 分隔的小写形式（Windows 下比较用）。
          
      en: >
          Public entry normalize_relative of Pure Path Derivation.
          
  - protocol: rpc
    path: "gameclean.paths.relative_label"
    description:
      zh: >
          条目在**备份清单**里的相对路径（相对游戏目录，用 `/` 分隔）。
          
      en: >
          Public entry relative_label of Pure Path Derivation.
          
  - protocol: rpc
    path: "gameclean.paths.backup_root"
    description:
      zh: >
          净化备份区（`runtime\game_backup\`）：**在游戏目录之外**，只移动不删除。
          
      en: >
          Public entry backup_root of Pure Path Derivation.
          
  - protocol: rpc
    path: "gameclean.paths.manifest_path"
    description:
      zh: >
          某一份备份的清单。
          
      en: >
          Public entry manifest_path of Pure Path Derivation.
          
  - protocol: rpc
    path: "gameclean.paths.files_dir"
    description:
      zh: >
          某一份备份里**保存文件的地方**（清单里的相对路径就是这里的路径）。
          
      en: >
          Public entry files_dir of Pure Path Derivation.
          
deps:
  - kind: reference
    to: modecontroller.backend.gameclean.interface.constants
    label: {zh: "备份目录名", en: "Backup dir names"}
---
