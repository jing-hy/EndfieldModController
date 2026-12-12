---
uid: f4fc071a
id: modecontroller.backend.deps.interface.upstream
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "上游挑包", en: "Upstream File Picking"}
description:
  zh: >
      GameBanana 挑要装的那个文件（主文件优先，排除示例/工具）、GitHub asset 挑选。
      
  en: >
      Pick the GameBanana file to install (main file first, examples and tools excluded) and pick GitHub assets.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.635Z"
fingerprint: 75fca9d779d8522a061c68f960f251b15c5846637e9c5417e7a69d3dfef9aa8e
source:
  - path: "endfieldmodcontroller/deps/upstream.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.upstream.latest_gamebanana_file"
    description:
      zh: >
          挑主文件。
          
      en: >
          Pick the main file.
          
---
