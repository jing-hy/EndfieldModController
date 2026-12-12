---
uid: d1a50104
id: modecontroller.backend.dlss5.interface.upstream
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "上游版本查询", en: "Upstream Version Lookups"}
description:
  zh: >
      ReShade 首页版本号（容忍 500、取不到退内置基线）、GitHub release 与提交、已装 exe 版本。
      
  en: >
      ReShade homepage version (tolerates 500 and falls back to a built-in baseline), GitHub releases and commits, installed exe version.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.642Z"
fingerprint: a2dac1df1239028bd28b675ec85ba9b858a8f8405adc5b115f30d657712a4d8f
source:
  - path: "endfieldmodcontroller/dlss5/upstream.py"
    line: 1
    end_line: 70
apis:
  - protocol: rpc
    path: "reshade_latest_version"
    description:
      zh: >
          ReShade 安装器版本号（容忍 500、退内置基线）。
          
      en: >
          ReShade installer version, tolerating 500 and falling back to the built-in baseline.
          
  - protocol: rpc
    path: "latest_release"
    description:
      zh: >
          GitHub 最新 release。
          
      en: >
          Latest GitHub release.
          
  - protocol: rpc
    path: "latest_commit"
    description:
      zh: >
          GitHub 默认分支最新提交。
          
      en: >
          Latest commit on the repo's default branch.
          
  - protocol: rpc
    path: "release_by_tag"
    description:
      zh: >
          按 tag 精确取 release。
          
      en: >
          Gets a release by exact tag.
          
  - protocol: rpc
    path: "file_version"
    description:
      zh: >
          读已装文件的版本资源。
          
      en: >
          Reads the version resource of an installed file.
          
deps:
  - kind: call
    to: modecontroller.backend.deps.facade
    label: {zh: "HTTP 抓取", en: "HTTP fetch"}
  - kind: call
    to: modecontroller.backend.components.github
    label: {zh: "release 与提交", en: "Releases and commits"}
  - kind: call
    to: modecontroller.backend.componentupdate.facade
    label: {zh: "读文件版本", en: "File version"}
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "常量", en: "Constants"}
---
