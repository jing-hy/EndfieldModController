---
uid: 602c45c6
id: modecontroller.backend.components.assets-runtime.usecases.importing
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产包导入", en: "Orchestrate"}
description:
  zh: >
      依赖页那个“导入随包 zip”：完整资产包先逐条校验（manifest 能解析、每个文件的全部分卷都在）再解包，缺卷直接拒绝；单份组件 zip 按 fatbin 内含架构识别变体后落到候选位。目录穿越被拦住，Lite 拒收含 ReShade 组的包。
      
  en: >
      The dependency page's import-a-zip action: a full bundle is verified entry by entry before extraction and rejected when a volume is missing; a single-component zip is identified by fatbin architectures and dropped into the candidate slot. Traversal is blocked and Lite refuses packages containing ReShade groups.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.985Z"
fingerprint: b770cc54027f2b0c3f64061aa8d030b3eca3a741f3bc9d450b8ab91da4438dfb
source:
  - path: "endfieldmodcontroller/usecases/assets/importing.py"
    line: 1
    end_line: 190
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
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
