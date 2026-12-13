---
uid: 70e448fd
id: modecontroller.backend.assets
parent: modecontroller.backend
tags: [issue30, assets]
name: {zh: "资产运行时", en: "Bundled"}
description:
  zh: >
      随包二进制资产（DLSS 运行库 + 无上游的 DLSS5 组件）：首次启动自动展开。门面 runtime_assets.py 只剩 re-export、转发与注入（组合根），真正的顺序与判断在用例层、真正的动手在接口层。
      
  en: >
      Bundled binary assets (DLSS runtimes plus DLSS5 components with no public upstream): expanded automatically on first start. The runtime_assets.py facade only re-exports, forwards and injects the composition root; ordering and judgement live in the use cases, actual work in the interface layer.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.909Z"
fingerprint: c8d04e9973388af36952706758084a3b5d50897cd875aa56d0cf8f8342dad8f1
source:
  - path: "endfieldmodcontroller/runtime_assets.py"
    line: 1
    end_line: 353
---
