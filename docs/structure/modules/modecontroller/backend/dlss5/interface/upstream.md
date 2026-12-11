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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.338Z"
fingerprint: fbbeb91c26b8450d996685809e1792e194c500e193a3eec9f10e62f51c2a9495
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
    to: modecontroller.backend.components.download
    label: {zh: "HTTP 抓取", en: "HTTP fetch"}
  - kind: call
    to: modecontroller.backend.components.github
    label: {zh: "release 与提交", en: "Releases and commits"}
  - kind: call
    to: modecontroller.backend.upkeep.component-updates
    label: {zh: "读文件版本", en: "File version"}
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "常量", en: "Constants"}
---
