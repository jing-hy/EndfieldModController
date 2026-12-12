---
uid: 44f8daf6
id: modecontroller.backend.components.assets-runtime.interface.probes
parent: modecontroller.backend.components.assets-runtime.interface
tags: [issue30, assets]
name: {zh: "资产探测", en: "Probe"}
description:
  zh: >
      读 DLL 里 CUDA fatbin 记录声明的架构集合（启发式扫魔数与 header，不反汇编），回答"这份运行库能不能在本机跑"。哪份该给哪张卡的决策不在本模块。
      
  en: >
      Reads the CUDA architectures declared by a DLL's fatbin records (heuristic magic/header scan, no disassembly) to answer whether this runtime can run on this machine. Which runtime suits which GPU is decided elsewhere.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.499Z"
fingerprint: 954ec3e6a51a81e30043d7c1b3cadc9bf7363d7936c8f4bbb67cf92ffbb3b0a4
source:
  - path: "endfieldmodcontroller/assets/probes.py"
    line: 1
    end_line: 68
apis:
  - protocol: rpc
    path: "assets:dll_architectures"
    description:
      zh: >
          读 fatbin 记录，返回内含架构集合
          
      en: >
          Reads fatbin records and returns the contained architecture set
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
