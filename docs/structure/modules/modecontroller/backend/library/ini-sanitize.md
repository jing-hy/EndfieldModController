---
uid: b1d0a007
id: modecontroller.backend.library.ini-sanitize
parent: modecontroller.backend.library
tags: [ini, safety]
name: {zh: "ini 清理与损坏检测", en: "Ini Sanitising & Detection"}
description:
  zh: >
      在不弄坏 shader 汇编的前提下清理 ini 控制流：删掉没有对应 if 的控制流关键字，绝不碰 [ShaderRegex*.Pattern*] 里的汇编文本，并识别已被旧版本改坏（if_nz 配不上 endif）的文件。
      
  en: >
      Clean up ini control flow without breaking shader assembly: drop control-flow keywords that have no matching if, never touch [ShaderRegex*.Pattern*] text, and detect files already damaged by older versions (if_nz without endif).
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.831Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 1871
    end_line: 1937
  - path: "endfieldmodcontroller/core.py"
    line: 1940
    end_line: 1969
  - path: "endfieldmodcontroller/core.py"
    line: 1972
    end_line: 1986
apis:
  - protocol: rpc
    path: "sanitize_ini_control_flow"
    description:
      zh: >
          删掉配对不上的控制流关键字，**绝不碰 shader 汇编文本**。
          
      en: >
          Drop unmatched control-flow keywords while never touching shader assembly text.
          
  - protocol: rpc
    path: "ini_asm_if_unbalanced"
    description:
      zh: >
          那个历史 bug 的指纹：汇编文本里 `if_nz` 比 `endif` 多。
          
      en: >
          Fingerprint of the historical bug: shader-assembly if_nz outnumbering endif.
          
  - protocol: rpc
    path: "find_unbalanced_asm_inis"
    description:
      zh: >
          扫一棵目录树，列出所有带这个指纹的 ini。
          
      en: >
          Scan a tree and list every ini that carries that fingerprint.
          
---
