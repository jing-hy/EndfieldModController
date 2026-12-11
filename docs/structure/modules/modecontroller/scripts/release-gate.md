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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.529Z"
fingerprint: 6ce8d85255f1600e3ecbb42832ac1b8b9d275730e4e20b8804a11138689b57d7
source:
  - path: "scripts/release_gate.py"
    line: 1
    end_line: 42
apis: []
---
