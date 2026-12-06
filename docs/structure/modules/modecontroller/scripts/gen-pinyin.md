---
uid: b1d1400e
id: modecontroller.scripts.gen-pinyin
parent: modecontroller.scripts
tags: [data]
name: {zh: "生成拼音别名", en: "Generate Pinyin Aliases"}
description:
  zh: >
      给每个角色生成拼音别名，好让“用拼音命名的目录”也能对上中文角色名 —— 这决定了很多 Mod 到底被“认出来了”还是“未知角色”。
      
  en: >
      Generate pinyin aliases for every character so a folder named in pinyin still matches the Chinese character name — the difference between "recognised" and "unknown character" for a lot of mods.
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.975Z"
fingerprint: 8db019704f804ce71a690b5fbe0117890d6d1461ad571637d4eb05953940b932
source:
  - path: "scripts/gen_character_pinyin.py"
    line: 1
    end_line: 169
apis:
  - protocol: rpc
    path: "scripts.gen_character_pinyin"
    description:
      zh: >
          给每个角色生成拼音别名（**只在开发期**用 pypinyin，运行时不依赖它）。
          
      en: >
          Generate pinyin aliases for every character (dev-time only; the runtime never depends on pypinyin).
          
deps:
  - kind: reference
    to: modecontroller.backend.config.model
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.data-root
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.config.detect
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.library.character
    label: {zh: "调用其函数", en: "Calls its functions"}
---
