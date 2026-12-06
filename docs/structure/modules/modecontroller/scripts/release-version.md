---
uid: b1d14007
id: modecontroller.scripts.release-version
parent: modecontroller.scripts
tags: [version]
name: {zh: "版本号规则核对", en: "Version Rule Check"}
description:
  zh: >
      盯住版本号规则：本地版本必须等于「最新 GitHub Release + 1」，只推源码不发 Release 时不能改号 —— 三个入口各校验一遍，它就不可能走叉。同时提供测试版本号计算（test_version：以现有 beta 序号计数）与发版号校验（release_ready_version：拒绝带 beta 的发版构建）。
      
  en: >
      Keeps the version rule honest: local must equal <latest GitHub release + 1> and must not move when only source is pushed. Also computes test versions (test_version counts beta indexes) and validates release versions (release_ready_version rejects any beta).
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.258Z"
fingerprint: 4af0d7a9291b1a9af2663354c076fc0de0edaa47b06a5bbce9e3b5c05b79a7bc
source:
  - path: "scripts/release_version.py"
    line: 147
    end_line: 192
apis:
  - protocol: rpc
    path: "scripts.release_version.check"
    description:
      zh: >
          把版本号规则变成可执行核对：本地 = 最新 GitHub Release + 1；只推源码不发 Release 时**不改号**。
          
      en: >
          The version rule, executable: local must equal latest GitHub Release + 1; pushing source alone never bumps it.
          
---
