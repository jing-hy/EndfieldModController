---
uid: 44f8daf6
id: modecontroller.backend.assets.interface.probes
parent: modecontroller.backend.assets.interface
tags: [issue30, assets]
name: {zh: "资产探测", en: "Probe"}
description:
  zh: >
      读 DLL 里 CUDA fatbin 记录声明的架构集合（启发式扫魔数与 header，不反汇编），回答"这份运行库能不能在本机跑"。哪份该给哪张卡的决策不在本模块。
      
  en: >
      Reads the CUDA architectures declared by a DLL's fatbin records (heuristic magic/header scan, no disassembly) to answer whether this runtime can run on this machine. Which runtime suits which GPU is decided elsewhere.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.910Z"
fingerprint: 9362434659e1feebb715e93f70894766b743f39506a24163a765db6c27909c6e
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
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
