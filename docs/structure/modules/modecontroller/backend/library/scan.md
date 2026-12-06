---
uid: b1d0a005
id: modecontroller.backend.library.scan
parent: modecontroller.backend.library
tags: [scan]
name: {zh: "库扫描", en: "Library Scan"}
description:
  zh: >
      遍历库把目录变成 Mod 条目：支持扁平 / 分组 / _deps 三种布局，穿透单层包裹目录，按内容指纹标注重复副本，并产出带 group/kind/置信度的 ModInfo。
      
  en: >
      Walk the library and turn folders into mod entries: support flat / grouped / _deps layouts, peek through a single wrapper folder, mark duplicate copies by content fingerprint, and emit ModInfo objects with group, kind and confidence.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.832Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 810
    end_line: 811
  - path: "endfieldmodcontroller/core.py"
    line: 1339
    end_line: 1361
  - path: "endfieldmodcontroller/core.py"
    line: 1364
    end_line: 1439
  - path: "endfieldmodcontroller/core.py"
    line: 1505
    end_line: 1511
apis:
  - protocol: rpc
    path: "scan_library"
    description:
      zh: >
          遍历库，把每个 Mod 作为 ModInfo 返回（支持扁平 / 分组 / `_deps` 三种布局）。
          
      en: >
          Walk the library and return every mod as a ModInfo (flat / grouped / _deps layouts).
          
  - protocol: rpc
    path: "mod_fingerprint"
    description:
      zh: >
          Mod 目录的内容指纹，用来标注重复副本。
          
      en: >
          Content fingerprint of a mod folder, used to mark duplicate copies.
          
  - protocol: rpc
    path: "has_any_ini"
    description:
      zh: >
          这个目录（或其单层包裹目录）里有没有 ini。
          
      en: >
          Does the folder (or its single wrapper) contain an ini?
          
  - protocol: rpc
    path: "iter_ini_files"
    description:
      zh: >
          列出直接属于这个 Mod 的 ini 文件。
          
      en: >
          List the ini files that belong directly to a mod.
          
deps:
  - kind: call
    to: modecontroller.backend.library.classify
    label: {zh: "逐个目录做归类", en: "Classifies each folder"}
---
