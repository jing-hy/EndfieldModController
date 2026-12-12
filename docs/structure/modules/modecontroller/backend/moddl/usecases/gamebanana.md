---
uid: b88d48c5
id: modecontroller.backend.moddl.usecases.gamebanana
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "香蕉网归一", en: "GameBanana Normalisation"}
description:
  zh: >
      Mod id 识别、网站分类归一（根分类/路径）、更新记录解析、「这一版要下哪些文件」。
      
  en: >
      Mod id detection, category normalisation, update-record parsing and which files this version needs.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/usecases/moddl/gamebanana.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.gamebanana.split_mod_files"
    description:
      zh: >
          挑要下的文件。
          
      en: >
          Pick the files to download.
          
---
