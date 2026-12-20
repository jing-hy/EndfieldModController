---
uid: d47f782d
id: modecontroller.backend.assets.usecases.state
parent: modecontroller.backend.assets.usecases
tags: [issue30, assets]
name: {zh: "资产状态", en: "Build"}
description:
  zh: >
      依赖页与完整性检查读的同一份状态判据：每一项是已就位 / 待展开 / 已停用（被开关收进 _disabled）/ 备用候选（非本机在用的运行库变体）/ 内置资产缺失，外加资产包整体一条。判据只写在这一处。
      
  en: >
      One state judgement shared by the dependency page and the integrity check: in place, pending expansion, parked (moved into _disabled by a switch), spare candidate (a runtime variant not in effect), or bundled asset missing, plus one row for the bundle as a whole. Written only here.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: a202e9064535230ec0397b1105e53e603749a724328730691a0bb4ca246bc753
source:
  - path: "endfieldmodcontroller/usecases/assets/state.py"
    line: 1
    end_line: 129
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
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.assets.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
---
