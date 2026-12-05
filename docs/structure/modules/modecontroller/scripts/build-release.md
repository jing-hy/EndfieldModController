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
      
revision: 11ead98bc82c57a035d6048d8af846558b769746
updated_at: "2026-12-05T10:42:29.935Z"
fingerprint: e4b368bbe8bd0aea442d5f0dd23cdb26fa2913fed5fb0e34f03b25c345c5974b
source:
  - path: "scripts/build_release.py"
    line: 1
    end_line: 915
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
---
