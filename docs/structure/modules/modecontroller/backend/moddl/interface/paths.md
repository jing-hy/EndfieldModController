---
uid: 1aee8447
id: modecontroller.backend.moddl.interface.paths
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "落点与续传清理", en: "Landing Paths and Partials"}
description:
  zh: >
      下载落地目录；续传产物的清理一律问下载引擎（避免抄清单抄漏）。
      
  en: >
      Landing folder; partial cleanup always asks the download engine so file lists cannot drift.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.550Z"
fingerprint: 0a9e172f4bddba1bb99afe3b3848917d80133edd3d8230d1762ea7fc069c0b5f
source:
  - path: "endfieldmodcontroller/moddownload/paths.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.paths.downloads_dir"
    description:
      zh: >
          下载落地目录。
          
      en: >
          Landing folder.
          
---
