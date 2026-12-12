---
uid: b9fba384
id: modecontroller.backend.config.usecases.relocate
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "旧数据根自愈", en: "Data-root Self-healing"}
description:
  zh: >
      程序目录被改名/搬走后，把配置里旧根的绝对路径改回相对路径。三条判据从可靠到保守：有上次记录就跟着走；没记录只动已不存在或只剩空壳、且长得像数据根布局的；在用的与用户自定义的一律不碰（判据太激进会把备份目录改到库里）。
      
  en: >
      When the program folder is renamed or moved, rewrite absolute paths pointing at the old root back to relative ones. Three tests, from reliable to conservative: follow the recorded root; without a record only touch paths that no longer exist (or are an empty shell) and look like a data-root layout; never touch in-use or user-defined paths.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.489Z"
fingerprint: 20c146a22b3dbd7d110ea8f21fbbf1c824cda6d11947b91f5845f2da8b3622fc
source:
  - path: "endfieldmodcontroller/usecases/config/relocate.py"
    line: 1
    end_line: 113
apis:
  - protocol: rpc
    path: "config.usecases.relocate:relocate_stale_paths"
    description:
      zh: >
          改写旧根绝对路径并返回改动说明
          
      en: >
          Rewrite old-root paths, report changes
          
deps:
  - kind: dataflow
    to: modecontroller.backend.config.defaults
    to_api: "rpc:config_defaults:DATA_ROOT_RELATIVE_FIELDS"
    label: {zh: "遍历该相对的字段", en: "Walks relative fields"}
  - kind: call
    to: modecontroller.backend.config.paths
    label: {zh: "拆数据根尾部", en: "Splits data-root tail"}
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "经端口看磁盘", en: "Asks ports about disk"}
---
