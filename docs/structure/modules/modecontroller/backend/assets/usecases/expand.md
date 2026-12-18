---
uid: b1d11006
id: modecontroller.backend.assets.usecases.expand
parent: modecontroller.backend.assets.usecases
tags: [assets]
name: {zh: "资产修复与打包", en: "Asset Repair & Bundle"}
description:
  zh: >
      一键展开的唯一一份编排：先搬走退役引擎、剔除退役条目，缺组就拉资产包（带重试），然后普通资产批处理真实解压，最后按显卡架构落运行库——运行库结果插在返回列表首位。整段由组合根那把锁串行，避免两条启动路径并发展开同一个 165 MB 资产。
      
  en: >
      The single orchestration for expansion: retire stale engines and filter retired entries, fetch the bundle when a group is missing (with retries), run the ordinary asset batch for real, then place the runtime by GPU architecture while inserting its result first. The whole stretch is serialized by the composition root's lock so two startup paths cannot expand the same 165 MB asset concurrently.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.628Z"
fingerprint: 88bea9fa0e1c3e8d126feace3763295eeeb1fd5e7675df8ffb3aa21f9046c83b
source:
  - path: "endfieldmodcontroller/usecases/assets/expand.py"
    line: 1
    end_line: 172
apis:
  - protocol: rpc
    path: "ensure_all"
    description:
      zh: >
          展开所有随包资产里缺失的文件（进程内串行）
          
      en: >
          Expands every missing bundled asset, serialized in-process
          
deps:
  - kind: call
    to: modecontroller.backend.assets.usecases.bundle
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.install
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.retire
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.assets.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.assets.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
