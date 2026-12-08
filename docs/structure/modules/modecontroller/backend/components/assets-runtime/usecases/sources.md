---
uid: 6610067d
id: modecontroller.backend.components.assets-runtime.usecases.sources
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产来源规则", en: "Decide"}
description:
  zh: >
      随包资产的来源规则：多个候选根之间按条目合并（优先级高的先出、同名取先出现的），每个条目带上它自己所在的根；“每一组都得有来源”才说明资产完整；已退役的旧 NR 引擎在展开前就从清单剔除。Lite 版本整组不展开。
      
  en: >
      The source rules: merge candidate roots entry by entry (higher priority first, first occurrence wins) while each entry keeps its own root; every group must have a source before assets count as complete; retired NR addons are filtered out before expansion. The Lite edition expands nothing.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T17:14:38.373Z"
fingerprint: df226e9c3a1a0648a2c9cfb71292ddceb15ab78166c15147e0881034d52d2606
source:
  - path: "endfieldmodcontroller/usecases/assets/sources.py"
    line: 1
    end_line: 101
apis:
  - protocol: rpc
    path: "iter_assets"
    description:
      zh: >
          按条目合并多个候选根后逐条产出
          
      en: >
          Yields entries after merging candidate roots entry by entry
          
  - protocol: rpc
    path: "manifest_entries"
    description:
      zh: >
          本机全部可用资产条目（Lite 下为空）
          
      en: >
          Every usable asset entry on this machine (empty under Lite)
          
  - protocol: rpc
    path: "missing_asset_groups"
    description:
      zh: >
          哪些资产组一个来源都没有
          
      en: >
          Which asset groups have no source at all
          
  - protocol: rpc
    path: "filter_retired"
    description:
      zh: >
          清单里剔除已退役的旧 NR 引擎
          
      en: >
          Removes retired NR addons from the entry list
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
