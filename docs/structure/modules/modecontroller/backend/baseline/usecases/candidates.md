---
uid: f913e17d
id: modecontroller.backend.baseline.usecases.candidates
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "候选清单", en: "Candidate Files"}
description:
  zh: >
      要核对的文件清单（固定候选 + 随包扫到的 dll 名）与快照查询。
      
  en: >
      要核对的文件清单（固定候选 + 随包扫到的 dll 名）与快照查询。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.318Z"
fingerprint: 31083276f4eb0693960c55e00d67e782cf4c62ebe126522742b1087401aaa95d
source:
  - path: "endfieldmodcontroller/usecases/baseline/candidates.py"
apis:
  - protocol: rpc
    path: "baseline.candidate_files"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.candidate_snapshot_entry"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
