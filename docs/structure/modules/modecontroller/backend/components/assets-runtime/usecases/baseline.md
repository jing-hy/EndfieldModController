---
uid: b1d11005
id: modecontroller.backend.components.assets-runtime.usecases.baseline
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [baseline]
name: {zh: "资产基线", en: "Asset Baseline"}
description:
  zh: >
      随包组件与“实测可用基线”的差异：缺失 / 大小不符 / 内容不符三类，判据一律用文件大小加可选 sha256（不用崩溃日志里的内存映像大小）。DLSS5 运行库只按本机生效那一份判，否则会在两版之间来回替换 165 MB。另提供带指纹的运行时件清单与可直接塞进诊断包的文本。
      
  en: >
      Differences between bundled components and the measured-good baseline: missing, size mismatch, content mismatch, judged by file size plus optional sha256 (never the memory-image size from crash logs). The DLSS5 runtime is judged only against the variant in effect, otherwise 165 MB would be swapped back and forth. Also renders a fingerprinted runtime inventory and a diagnostic-bundle text block.
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.692Z"
fingerprint: 02cf5d8db02d1aeca9e646980a2a1a2c7fe411dc172e603ac0da90def9afc555
source:
  - path: "endfieldmodcontroller/usecases/assets/baseline.py"
    line: 1
    end_line: 169
apis:
  - protocol: rpc
    path: "baseline_mismatches"
    description:
      zh: >
          与基线的差异列表（供自检告警）
          
      en: >
          List of differences from the baseline, for self-check warnings
          
  - protocol: rpc
    path: "baseline_summary"
    description:
      zh: >
          一行式摘要
          
      en: >
          One-line summary
          
  - protocol: rpc
    path: "runtime_inventory"
    description:
      zh: >
          运行时件清单（名字/字节/摘要/基线标记）
          
      en: >
          Runtime inventory with name, size, digest and baseline mark
          
  - protocol: rpc
    path: "inventory_text"
    description:
      zh: >
          清单的可读文本
          
      en: >
          Human-readable inventory text
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.dlssnr
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
---
