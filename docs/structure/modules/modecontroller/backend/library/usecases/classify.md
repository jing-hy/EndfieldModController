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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.355Z"
fingerprint: 2f95a468d94bc2ab497785d4531d35ad02a1e3c5327f478b499cde479b42a35b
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
