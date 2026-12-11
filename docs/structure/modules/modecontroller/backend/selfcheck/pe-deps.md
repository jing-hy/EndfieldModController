---
uid: 6a12083c
id: modecontroller.backend.selfcheck.pe-deps
parent: modecontroller.backend.selfcheck
name: {zh: "PE 依赖预检", en: "PE Dependency Precheck"}
description:
  zh: >
      启动前读 DLL/EXE 的静态导入表，逐个查能否在游戏目录 / System32 / SysWOW64 解析到，列出解析不到的依赖（纯标准库，不依赖 pefile）。
      
  en: >
      Reads the static import tables of DLLs/EXEs before launch and lists dependencies that cannot be resolved in game dir / System32 / SysWOW64, using only the standard library.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.380Z"
fingerprint: c8c73b3385de23846cf5b20ed76ec9fe3ae28c723484dab03ebd9259c51d5b53
source:
  - path: "endfieldmodcontroller/pedeps.py"
    line: 1
    end_line: 242
apis:
  - protocol: rpc
    path: "pe_imports"
    description:
      zh: >
          读一个 PE 的导入表
          
      en: >
          Read a PE import table
          
  - protocol: rpc
    path: "pe_machine"
    description:
      zh: >
          PE 架构（x86/x64）
          
      en: >
          PE machine type
          
  - protocol: rpc
    path: "check_paths"
    description:
      zh: >
          批量检查一批文件的依赖
          
      en: >
          Check a batch of files
          
  - protocol: rpc
    path: "resolve_dependency"
    description:
      zh: >
          解析单个 DLL 依赖
          
      en: >
          Resolve one DLL dependency
          
  - protocol: rpc
    path: "report_lines"
    description:
      zh: >
          把结果写成可读的行
          
      en: >
          Render results as readable lines
          
---
