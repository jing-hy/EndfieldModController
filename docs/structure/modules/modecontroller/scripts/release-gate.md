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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.574Z"
fingerprint: 6ce8d85255f1600e3ecbb42832ac1b8b9d275730e4e20b8804a11138689b57d7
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
