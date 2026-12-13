---
uid: d1a50106
id: modecontroller.backend.dlss5.interface.runtime
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "运行库与显卡架构", en: "Runtime and GPU Architectures"}
description:
  zh: >
      本机显卡代次、DLL 里含哪些架构、nvngx 资产组根、把选中的那份运行库落到目标名。
      
  en: >
      Local GPU generation, architectures inside a DLL, the nvngx asset group root, and placing the chosen runtime under its fixed target name.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.936Z"
fingerprint: 66780d838b20ed23b14b81c5f3fb97720670131fec11413b7edfb7c2c16f3764
source:
  - path: "endfieldmodcontroller/dlss5/runtime.py"
    line: 1
    end_line: 36
apis:
  - protocol: rpc
    path: "best_sm"
    description:
      zh: >
          本机显卡代次。
          
      en: >
          Local GPU generation.
          
  - protocol: rpc
    path: "dll_architectures"
    description:
      zh: >
          DLL 里含哪些架构。
          
      en: >
          Which architectures a DLL carries.
          
  - protocol: rpc
    path: "ensure_dlssnr"
    description:
      zh: >
          把选中那份运行库落到固定目标名。
          
      en: >
          Places the chosen runtime under its fixed target name.
          
deps:
  - kind: call
    to: modecontroller.backend.assets.usecases.expand
    label: {zh: "资产选择与落位", en: "Asset selection"}
  - kind: call
    to: modecontroller.backend.observe.device
    label: {zh: "设备事实", en: "Device facts"}
---
