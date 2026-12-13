---
uid: 8f690652
id: modecontroller.scripts.release-gate
parent: modecontroller.scripts
tags: [scripts, release]
name: {zh: "发版闸", en: "Release Gate"}
description:
  zh: >
      v2 重构期禁用发布链路的统一闸：读仓库根的 RELEASE_DISABLED，存在即让 --release 构建、备附件、上传附件三个入口直接退出；测试构建不受影响。
      
  en: >
      Single gate that blocks the release chain while the v2 refactor is in progress (flag file RELEASE_DISABLED).
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.987Z"
fingerprint: f13cedbf777ceb1d780d28afe2b835b563f43d583c2516dcc3153c0a822a65dd
source:
  - path: "scripts/release_gate.py"
    line: 1
    end_line: 42
apis:
  - protocol: rpc
    path: "release-gate.release-gate.ROOT"
    description:
      zh: >
          ROOT
          
      en: >
          ROOT
          
---
