---
uid: b1d14006
id: modecontroller.scripts.build-release
parent: modecontroller.scripts
tags: [release]
name: {zh: "发布构建", en: "Release Build"}
description:
  zh: >
      一条命令走完发布构建：测试构建先自动把版本号推进到「最新 Release + 1」加 -beta.N（序号由本脚本计数并写回 version.py），再核对版本规则、随包组件版本表与离线依赖包、重建 exe、按需构伪旧版、归置产物并同步测试目录；发版构建必须加 --release（版本号是正式号，否则中止）。
      
  en: >
      One command for the whole build: test builds first advance the version to <latest release + 1>-beta.N (index counted here and written back to version.py), then check version rules, bundled component table and deps bundle, rebuild the exe, optionally build a fake-old, archive and sync to modtest. Release builds must pass --release and a plain version.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.381Z"
fingerprint: f111da2622d6323a0b85a43d5dd21e7408d0301c10939b009e469899dbc4adbf
source:
  - path: "scripts/build_release.py"
    line: 1
    end_line: 909
apis:
  - protocol: rpc
    path: "scripts.build_release"
    description:
      zh: >
          一条命令走完发布构建：版本号规则 → 静态检查 → 组件版本表/离线包闸 → 测试 → exe → 伪旧版 → 归置 `_old` → 同步测试目录。
          
      en: >
          One-command release build: version rule → static checks → component-table/offline-bundle gate → tests → exe → fake-old copy → tidy _old → sync the test directory.
          
deps:
  - kind: call
    to: modecontroller.scripts.release-version
    label: {zh: "核对版本规则", en: "Checks version rule"}
  - kind: call
    to: modecontroller.scripts.build-exe
    label: {zh: "子进程构建 exe", en: "Builds the exe"}
  - kind: call
    to: modecontroller.scripts.snapshot
    label: {zh: "子进程打状态快照", en: "Takes a snapshot"}
  - kind: call
    to: modecontroller.scripts.build-addon
    label: {zh: "子进程编译面板", en: "Builds the addon"}
  - kind: call
    to: modecontroller.scripts.push
    label: {zh: "发版后调用推送", en: "Pushes after release"}
---
