---
uid: 1924b37f
id: modecontroller.backend.config.roots
parent: modecontroller.backend.config
tags: [config, paths, packaging]
name: {zh: "根路径与内置布局", en: "Roots & Built-in Layout"}
description:
  zh: >
      程序自己住哪儿的唯一判据：数据根（打包后必须落在 exe 旁边，否则配置写进临时解压目录、一退出就消失）与只读资源根（打包后必须走解压目录，否则随包 addon 永远找不到），以及内置 XXMI 启动器在两处已知布局里的查找。
      
  en: >
      The single source for where the program lives: the writable data root (next to the exe when frozen, or config vanishes with the temp dir) and the read-only resource root (inside the unpack dir, or bundled addons are never found), plus the built-in XXMI launcher lookup across two known layouts.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.313Z"
fingerprint: b46283ab76c6aba74a17b6525428c9c3dd9278f0a037392550d4638519ef511b
source:
  - path: "endfieldmodcontroller/config_roots.py"
    line: 1
    end_line: 79
apis:
  - protocol: rpc
    path: "config_roots:resource_root"
    description:
      zh: >
          只读资源根（_MEIPASS）
          
      en: >
          Read-only resource root (_MEIPASS)
          
  - protocol: rpc
    path: "config_roots:builtin_xxmi_launcher"
    description:
      zh: >
          在内置运行环境里找 XXMI 启动器
          
      en: >
          Locate the built-in XXMI launcher
          
---
