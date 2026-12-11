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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.323Z"
fingerprint: 4b94aae7fb90c96c9aff83860d8dab7cce75ba509e6c1a7a97951f1f2c62f688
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
    to: modecontroller.backend.components.assets-runtime.usecases.expand
    label: {zh: "资产选择与落位", en: "Asset selection"}
  - kind: call
    to: modecontroller.backend.observe.device
    label: {zh: "设备事实", en: "Device facts"}
---
