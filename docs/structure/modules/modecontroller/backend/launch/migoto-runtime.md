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
      
revision: 48d4ce0ee436984b3bda4f420d45b6e5c36dea1e
updated_at: "2026-11-29T07:13:59.212Z"
fingerprint: b180e94a510cefd184f5d9f183137c5e9bc867357b1a125f3e2ccb55530bb429
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 57
    end_line: 141
  - path: "endfieldmodcontroller/launcher.py"
    line: 4406
    end_line: 7765
  - path: "endfieldmodcontroller/launcher.py"
    line: 5067
    end_line: 8385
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
