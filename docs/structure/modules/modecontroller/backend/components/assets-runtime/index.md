---
uid: 70e448fd
id: modecontroller.backend.components.assets-runtime
parent: modecontroller.backend.components
tags: [issue30, assets]
name: {zh: "资产运行时", en: "Bundled"}
description:
  zh: >
      随包二进制资产（DLSS 运行库 + 无上游的 DLSS5 组件）：首次启动自动展开。门面 runtime_assets.py 只剩 re-export、转发与注入（组合根），真正的顺序与判断在用例层、真正的动手在接口层。
      
  en: >
      Bundled binary assets (DLSS runtimes plus DLSS5 components with no public upstream): expanded automatically on first start. The runtime_assets.py facade only re-exports, forwards and injects the composition root; ordering and judgement live in the use cases, actual work in the interface layer.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.478Z"
fingerprint: 11f866d3f1457623ab89eee4235c7828b7fdfbf48e3548ba0566d98cede4a23a
source:
  - path: "endfieldmodcontroller/runtime_assets.py"
    line: 1
    end_line: 353
---
