---
uid: 602c45c6
id: modecontroller.backend.assets.usecases.importing
parent: modecontroller.backend.assets.usecases
tags: [issue30, assets]
name: {zh: "资产包导入", en: "Orchestrate"}
description:
  zh: >
      依赖页那个“导入随包 zip”：完整资产包先逐条校验（manifest 能解析、每个文件的全部分卷都在）再解包，缺卷直接拒绝；单份组件 zip 按 fatbin 内含架构识别变体后落到候选位。目录穿越被拦住，Lite 拒收含 ReShade 组的包。
      
  en: >
      The dependency page's import-a-zip action: a full bundle is verified entry by entry before extraction and rejected when a volume is missing; a single-component zip is identified by fatbin architectures and dropped into the candidate slot. Traversal is blocked and Lite refuses packages containing ReShade groups.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.657Z"
fingerprint: f6b2c4069c9e5afff576d0e50838abccbaa52b576e7814b5807ec6689ce185a1
source:
  - path: "endfieldmodcontroller/usecases/assets/importing.py"
    line: 1
    end_line: 177
apis:
  - protocol: rpc
    path: "import_bundle"
    description:
      zh: >
          导入依赖的随包 zip（校验后落盘）
          
      en: >
          Imports a dependency asset zip after verification
          
deps:
  - kind: reference
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.assets.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.assets.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
