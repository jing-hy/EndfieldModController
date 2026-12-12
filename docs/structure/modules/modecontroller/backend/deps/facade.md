---
uid: a70578f2
id: modecontroller.backend.deps.facade
parent: modecontroller.backend.deps
tags: [refactor-v2]
name: {zh: "依赖门面与组合根", en: "Dependency Facade"}
description:
  zh: >
      只做 re-export 与注入；`_http_get` / `extract_archive` 等 23 个公共原语按名保留（八个域在调）。
      
  en: >
      Re-exports and injection only; all 23 shared primitives such as _http_get and extract_archive keep their names because eight domains call them.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.696Z"
fingerprint: 7ab1476775a6ae46ee1919c6a385fd3c823d14c679057cfc3916d67fe20f0514
source:
  - path: "endfieldmodcontroller/dependencies.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.facade.update_all"
    description:
      zh: >
          批量更新依赖。
          
      en: >
          Update all dependencies.
          
  - protocol: rpc
    path: "deps.facade.dependency_report"
    description:
      zh: >
          依赖报告。
          
      en: >
          Dependency report.
          
  - protocol: rpc
    path: "deps.facade.extract_archive"
    description:
      zh: >
          解包（公共原语）。
          
      en: >
          Unpack (shared primitive).
          
---
