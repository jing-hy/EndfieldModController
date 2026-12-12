---
uid: e5c07d50
id: modecontroller.backend.library.usecases.classify
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "分类归组", en: "Classification"}
description:
  zh: >
      辅助/界面/壁纸/贴图/服装/触摸的判定与分组。
      
  en: >
      辅助/界面/壁纸/贴图/服装/触摸的判定与分组。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.528Z"
fingerprint: 923ab80c4da8c5498a5b30f9c0a8f9d680af1636f6de3b5f3c502e1aacdb2c49
source:
  - path: "endfieldmodcontroller/usecases/library/classify.py"
    line: 1
    end_line: 381
apis:
  - protocol: rpc
    path: "guess_mod_description"
    description:
      zh: >
          对外接口 guess_mod_description
          
      en: >
          Public entry guess_mod_description
          
  - protocol: rpc
    path: "is_dependency_package"
    description:
      zh: >
          对外接口 is_dependency_package
          
      en: >
          Public entry is_dependency_package
          
  - protocol: rpc
    path: "site_category_character"
    description:
      zh: >
          对外接口 site_category_character
          
      en: >
          Public entry site_category_character
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
