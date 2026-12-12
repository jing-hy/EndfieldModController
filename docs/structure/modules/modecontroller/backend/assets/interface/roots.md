---
uid: bcbaae1b
id: modecontroller.backend.assets.interface.roots
parent: modecontroller.backend.assets.interface
tags: [issue30, assets]
name: {zh: "资产清单", en: "Resolve"}
description:
  zh: >
      回答"这台机器上有哪些带 manifest.json 的资产目录、某个目录的清单里写了什么"：候选根全部按优先级返回（供上层按条目合并），并提供清单原文读取。哪些根算数、怎么合并的判据在用例层。
      
  en: >
      Answers which asset directories with a manifest.json exist on this machine and what a given directory declares. Returns every candidate root in priority order so callers can merge entry by entry, and reads manifest contents. Which roots count and how they merge is a use-case judgement.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.655Z"
fingerprint: 4e671f3c910708dac82c588d631526d516cc339c4f3c30ac6e865806867c1d89
source:
  - path: "endfieldmodcontroller/assets/roots.py"
    line: 1
    end_line: 104
apis:
  - protocol: rpc
    path: "asset_roots"
    description:
      zh: >
          某组资产的全部候选根（按优先级）
          
      en: >
          All candidate roots for a group, in priority order
          
  - protocol: rpc
    path: "group_root"
    description:
      zh: >
          某组优先级最高的那个根
          
      en: >
          The highest-priority root for a group
          
  - protocol: rpc
    path: "assets:load_manifest"
    description:
      zh: >
          读取某个资产根的清单原文
          
      en: >
          Reads an asset-root manifest
          
deps:
  - kind: reference
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
---
