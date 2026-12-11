---
uid: 908705dc
id: modecontroller.backend.components.assets-runtime.usecases.dlssnr
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "NR 运行库选型", en: "NR Runtime Selection"}
description:
  zh: >
      按本机显卡代次决定该用哪一份 DLSS5 神经渲染运行库：先看已就位那份是否真的含本机架构（只认 marker 里的 arch，绝不看 sm），再按变体优先级挑“在位且含本机架构”的候选，都没有就说清缺哪份、下一步怎么办。只判断，不落盘。
      
  en: >
      Decides which DLSS5 neural-rendering runtime this machine should use: first checks whether the installed file really carries this machine's architectures (reading only marker arch, never sm), then picks the first available candidate containing them, and otherwise explains what is missing and what to do next. Pure judgement, no placement.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.480Z"
fingerprint: 400b8e86b33a8c11b8786829e4a68448a71ab2b7974dcef34cc2d722577e13ac
source:
  - path: "endfieldmodcontroller/usecases/assets/dlssnr.py"
    line: 1
    end_line: 222
apis:
  - protocol: rpc
    path: "select_dlssnr_variant"
    description:
      zh: >
          给出本机该用哪一份运行库及依据
          
      en: >
          Returns which runtime this machine should use, with the reason
          
  - protocol: rpc
    path: "variant_from_name"
    description:
      zh: >
          源文件名 → 变体
          
      en: >
          Source file name to variant
          
  - protocol: rpc
    path: "variant_for_architectures"
    description:
      zh: >
          内含架构 → 变体
          
      en: >
          Contained architectures to variant
          
  - protocol: rpc
    path: "installed_matches"
    description:
      zh: >
          已就位那份是否含本机架构
          
      en: >
          Whether the installed file carries this machine's architectures
          
  - protocol: rpc
    path: "read_dlssnr_marker"
    description:
      zh: >
          读上次落位记录
          
      en: >
          Reads the last placement marker
          
  - protocol: rpc
    path: "write_dlssnr_marker"
    description:
      zh: >
          记下这份是哪一变体、含哪些架构
          
      en: >
          Records which variant was placed and its architectures
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.models
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
