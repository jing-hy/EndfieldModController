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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.701Z"
fingerprint: e92152fb1c2031df1a3cb1b393a15d94748b1eed6c9c0d456226c95a4a2a3b22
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
