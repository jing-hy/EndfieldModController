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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.643Z"
fingerprint: 80d3b621260cb96a94580ec1d85f548c50b6750745cc63127c131514c1e22e28
source:
  - path: "endfieldmodcontroller/usecases/dlss5/batch.py"
    line: 1
    end_line: 59
apis: []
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
