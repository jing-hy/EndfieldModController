---
uid: c01a0002
id: modecontroller.backend.download.usecases.state
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "进程内状态", en: "In-process State"}
description:
  zh: >
      加速是否在跑、上一次的下载报告、线路域名冷却、用户选的加速策略/线路模式/手选镜像，以及有没有 GitHub token 的结论。只有内存里的字典与锁。
      
  en: >
      Whether a boost is running, the last report, DNS cooldown per line, user policy/line-mode/mirror, and the cached token verdict. In-memory only.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.530Z"
fingerprint: 2dbe94a1436d007fe68edddd837ef2f50e6a7634432f582e1fcbfa981b0b70ae
source:
  - path: "endfieldmodcontroller/usecases/net/state.py"
    line: 1
    end_line: 154
apis:
  - protocol: rpc
    path: "download.state.MIRROR_MODES"
    description:
      zh: >
          MIRROR_MODES
          
      en: >
          MIRROR_MODES
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "纯数据依赖", en: "Pure data"}
---
