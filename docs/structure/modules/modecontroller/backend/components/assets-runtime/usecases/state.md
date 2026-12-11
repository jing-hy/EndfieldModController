---
uid: d47f782d
id: modecontroller.backend.components.assets-runtime.usecases.state
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产状态", en: "Build"}
description:
  zh: >
      依赖页与完整性检查读的同一份状态判据：每一项是已就位 / 待展开 / 已停用（被开关收进 _disabled）/ 备用候选（非本机在用的运行库变体）/ 内置资产缺失，外加资产包整体一条。判据只写在这一处。
      
  en: >
      One state judgement shared by the dependency page and the integrity check: in place, pending expansion, parked (moved into _disabled by a switch), spare candidate (a runtime variant not in effect), or bundled asset missing, plus one row for the bundle as a whole. Written only here.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.481Z"
fingerprint: 772f300602178e6565a8cfd63fff6d6702c365d7e52aabe54d6cdc4cb87c1f6b
source:
  - path: "endfieldmodcontroller/usecases/assets/state.py"
    line: 1
    end_line: 121
apis:
  - protocol: rpc
    path: "asset_report"
    description:
      zh: >
          依赖页每一项的在位状态
          
      en: >
          Per-item status for the dependency page
          
  - protocol: rpc
    path: "stage_report"
    description:
      zh: >
          资产整体可用性
          
      en: >
          Overall asset availability
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
---
