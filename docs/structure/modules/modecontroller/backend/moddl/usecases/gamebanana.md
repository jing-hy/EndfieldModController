---
uid: b88d48c5
id: modecontroller.backend.moddl.usecases.gamebanana
parent: modecontroller.backend.moddl.usecases
tags: [refactor-v2]
name: {zh: "香蕉网归一", en: "GameBanana Normalisation"}
description:
  zh: >
      Mod id 识别、网站分类归一（根分类/路径）、更新记录解析、「这一版要下哪些文件」。
      
  en: >
      Mod id detection, category normalisation, update-record parsing and which files this version needs.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.774Z"
fingerprint: 972e7e04b2fd0f7346d6517914d2c2751600c67b92c724fd467c03dbe4961975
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
