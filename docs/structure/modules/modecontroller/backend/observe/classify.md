---
uid: b1d0f002
id: modecontroller.backend.observe.classify
parent: modecontroller.backend.observe
tags: [verdict]
name: {zh: "崩溃判定", en: "Crash Verdict"}
description:
  zh: >
      把证据变成判断：只有真的上传了崩溃转储才算崩；再判它属于哪类 —— 显卡着色器编译器、Mod 资源冲突、还是其它 —— 并对照 DLSS5 插件自己写的崩溃记录，避免两条链路给出矛盾结论。
      
  en: >
      Turn evidence into a verdict: only an uploaded crash dump counts as a crash; then attribute it — GPU shader compiler, mod resource conflict, or something else — and cross-check the DLSS5 add-on's own crash record so one verdict never contradicts another.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.667Z"
fingerprint: 290031a30b1600625d67e61803ac6f8ed9f87bb4c22b2bb35e87255fa9dbe7fd
source:
  - path: "endfieldmodcontroller/usecases/crash/verdict.py"
    line: 1
    end_line: 74
apis:
  - protocol: rpc
    path: "is_crash"
    description:
      zh: >
          is_crash
          
      en: >
          is_crash
          
  - protocol: rpc
    path: "combo_succeeded"
    description:
      zh: >
          combo_succeeded
          
      en: >
          combo_succeeded
          
  - protocol: rpc
    path: "classify_cause"
    description:
      zh: >
          classify_cause
          
      en: >
          classify_cause
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.conflicts
    label: {zh: "调用其函数", en: "Calls its functions"}
---
