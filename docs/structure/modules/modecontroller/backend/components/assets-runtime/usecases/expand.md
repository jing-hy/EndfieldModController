---
uid: b1d11006
id: modecontroller.backend.components.assets-runtime.usecases.expand
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [assets]
name: {zh: "资产修复与打包", en: "Asset Repair & Bundle"}
description:
  zh: >
      一键展开的唯一一份编排：先搬走退役引擎、剔除退役条目，缺组就拉资产包（带重试），然后普通资产批处理真实解压，最后按显卡架构落运行库——运行库结果插在返回列表首位。整段由组合根那把锁串行，避免两条启动路径并发展开同一个 165 MB 资产。
      
  en: >
      The single orchestration for expansion: retire stale engines and filter retired entries, fetch the bundle when a group is missing (with retries), run the ordinary asset batch for real, then place the runtime by GPU architecture while inserting its result first. The whole stretch is serialized by the composition root's lock so two startup paths cannot expand the same 165 MB asset concurrently.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.622Z"
fingerprint: 58c4cd57e7787bcd71d8a51593152c0bf03f303a7c458cd9e1999d5464a2512a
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
    to: modecontroller.backend.components.assets-runtime.usecases.bundle
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.install
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.retire
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
