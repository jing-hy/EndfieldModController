---
uid: 4afe3cf8
id: modecontroller.backend.deps.usecases.missing
parent: modecontroller.backend.deps.usecases
tags: [refactor-v2]
name: {zh: "缺失挑选", en: "Missing Selection"}
description:
  zh: >
      按 Mod 需要的依赖名挑出缺失项。
      
  en: >
      Select the dependencies a mod requires that are not installed.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.513Z"
fingerprint: a8a21452e9faeb509ade4057119c7f69a1063046b465794515d93d2930f08396
source:
  - path: "endfieldmodcontroller/usecases/deps/missing.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.missing.select_missing_dependencies"
    description:
      zh: >
          挑缺失项。
          
      en: >
          Select missing items.
          
---
