---
uid: b1d0a004
id: modecontroller.backend.library.classify
parent: modecontroller.backend.library
tags: [classify]
name: {zh: "归类与资源判据", en: "Kind & Group Classification"}
description:
  zh: >
      判出一个目录到底是什么：侧车元数据、封面图、有没有换装资源，以及 kind/group 结论 —— 角色 Mod / 辅助 Mod / 依赖 / 工具；其中“依赖”必须同时满足“名字像依赖”且“不带换装资源”。
      
  en: >
      Work out what a folder actually is: sidecar metadata, cover image, whether it carries outfit resources, and the kind/group verdict — character vs assist vs dependency vs tool — where a dependency must both look like one and carry no outfit resources.
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.239Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 832
    end_line: 849
  - path: "endfieldmodcontroller/core.py"
    line: 881
    end_line: 902
  - path: "endfieldmodcontroller/core.py"
    line: 926
    end_line: 1021
  - path: "endfieldmodcontroller/core.py"
    line: 1222
    end_line: 1234
  - path: "endfieldmodcontroller/core.py"
    line: 1289
    end_line: 1329
apis:
  - protocol: rpc
    path: "infer_kind_and_group"
    description:
      zh: >
          判定一个目录的 kind（角色/辅助/依赖/工具）与它的互斥分组。
          
      en: >
          Decide a folder's kind (character/assist/dependency/tool) and its conflict group.
          
  - protocol: rpc
    path: "is_dependency_package"
    description:
      zh: >
          是不是真依赖包：**名字像依赖** 且 **自己不带换装资源**（两条同时满足）。
          
      en: >
          A real dependency package: name looks like one AND it carries no outfit resources.
          
  - protocol: rpc
    path: "has_mod_resources"
    description:
      zh: >
          这个目录带不带 Meshes/Textures 之类的换装资源。
          
      en: >
          Does this folder carry meshes/textures (i.e. an outfit rather than a helper)?
          
  - protocol: rpc
    path: "looks_like_assist"
    description:
      zh: >
          是不是非换装的辅助 Mod（skip 型 ini、无资源、且归不到任何角色）。
          
      en: >
          Does this look like a non-outfit helper mod (skip inis, no resources, no character)?
          
  - protocol: rpc
    path: "find_cover"
    description:
      zh: >
          给 Mod 卡片找一张可用的封面图。
          
      en: >
          Find a usable cover image for a mod card.
          
---
