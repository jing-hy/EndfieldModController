---
uid: d1a5010d
id: modecontroller.backend.dlss5.usecases.batch
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "一键装全部", en: "Install Everything"}
description:
  zh: >
      保序跑完所有组件，单项失败不中断，最后对失败项集中重试，结果归成已安装/已是最新/失败/跳过。
      
  en: >
      Runs every component in order, keeps going on failure, retries the failures at the end, and labels results as installed/current/failed/skipped.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.706Z"
fingerprint: a8cafe0b0722c019d0f812127dbd1de382cb854a0bb380a8c51d9a3d009c5cc6
source:
  - path: "endfieldmodcontroller/usecases/dlss5/batch.py"
    line: 1
    end_line: 59
apis:
  - protocol: rpc
    path: "dlss5.batch.ensure_all"
    description:
      zh: >
          按顺序安装/更新所有在线组件。默认只补缺失的，不动已就位的。
          
      en: >
          Public entry ensure_all of Install Everything.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases.catalog
    label: {zh: "清单", en: "Catalog"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.install
    label: {zh: "逐项安装", en: "Installer"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.ports
    label: {zh: "端口", en: "Ports"}
  - kind: call
    to: modecontroller.backend.dlss5.usecases.state
    label: {zh: "在位判断", en: "Presence"}
---
