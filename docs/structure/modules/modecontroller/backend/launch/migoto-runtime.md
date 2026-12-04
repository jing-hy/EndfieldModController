---
uid: b1d0d007
id: modecontroller.backend.launch.migoto-runtime
parent: modecontroller.backend.launch
tags: [loader]
name: {zh: "loader 运行时", en: "Loader Runtime"}
description:
  zh: >
      真正干注入的 loader：把运行时摆到游戏旁边、告诉 d3dx 用哪个 loader 目标、拉起多开 loader exe —— 含识别并迁移旧的框架布局。
      
  en: >
      The loader that actually injects: assemble the runtime beside the game, tell d3dx which loader target to use, and start the multi-loader exe — including detecting and migrating the legacy framework layout.
      
revision: d7a2fdc968393f67e34409fb13eee54b1bda3cdc
updated_at: "2026-12-04T17:08:26.748Z"
fingerprint: 9fdb8db96eef9a4b99aeadd39149831e856c23a54ed2f6e37e6c9e6bc4b18928
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 57
    end_line: 141
  - path: "endfieldmodcontroller/launcher.py"
    line: 4862
    end_line: 8677
  - path: "endfieldmodcontroller/launcher.py"
    line: 5523
    end_line: 9297
apis:
  - protocol: rpc
    path: "launcher.ensure_migoto_runtime"
    description:
      zh: >
          把 loader 运行时摆到游戏旁边；发现旧框架布局就顺手迁移。
          
      en: >
          Assemble the loader runtime beside the game, migrating the legacy framework layout if found.
          
  - protocol: rpc
    path: "launcher.launch_migoto_loader"
    description:
      zh: >
          拉起多开 loader exe。
          
      en: >
          Start the multi-loader exe.
          
---
