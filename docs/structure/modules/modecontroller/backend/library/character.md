---
uid: b1d0a003
id: modecontroller.backend.library.character
parent: modecontroller.backend.library
tags: [character]
name: {zh: "角色识别与别名", en: "Character Matching"}
description:
  zh: >
      判定一个 Mod 属于哪个角色：加载别名表与拼音快捷名，归一化文本，不确定时给出最可能的预识别，并返回候选项与置信度，让界面知道什么时候该问用户。
      
  en: >
      Decide which character a mod belongs to: load the alias table and its pinyin shortcuts, normalise text, guess the most likely character when unsure, and return candidates with a confidence level so the UI knows when to ask.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.829Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 520
    end_line: 568
  - path: "endfieldmodcontroller/core.py"
    line: 590
    end_line: 592
  - path: "endfieldmodcontroller/core.py"
    line: 612
    end_line: 649
  - path: "endfieldmodcontroller/core.py"
    line: 667
    end_line: 719
apis:
  - protocol: rpc
    path: "load_character_aliases"
    description:
      zh: >
          加载角色别名表（随包表 ∪ 运行时表，含拼音别名）。
          
      en: >
          Load the character alias table (bundled ∪ runtime, pinyin included).
          
  - protocol: rpc
    path: "match_character_detail"
    description:
      zh: >
          把 Mod 名匹配到角色，并给出置信度与候选项。
          
      en: >
          Match a mod name to characters and report confidence plus candidates.
          
  - protocol: rpc
    path: "guess_character"
    description:
      zh: >
          匹配不上时的预识别（**绝不抬高置信度**，卡片照旧显示待确认）。
          
      en: >
          Best-effort guess when nothing matched cleanly (never raises confidence).
          
  - protocol: rpc
    path: "compact_text"
    description:
      zh: >
          折叠空格/下划线/点/连字符，好让拼音命名的目录也能对上。
          
      en: >
          Fold spaces/underscores/dots/hyphens so pinyin folder names still match.
          
---
