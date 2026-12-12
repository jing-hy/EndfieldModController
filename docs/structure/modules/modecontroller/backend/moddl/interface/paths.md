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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
