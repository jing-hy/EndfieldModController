---
uid: b1d12008
id: modecontroller.backend.config.version
parent: modecontroller.backend.config
tags: [version]
name: {zh: "版本常量", en: "Version Constants"}
description:
  zh: >
      程序版本号与仓库坐标的唯一定义处 —— 自更新、发布脚本与界面比对的都是同一个字符串。版本比较只有 parse_version 一套口径：数字段 + 正式位 + beta 序号，因此 1.7.4-beta.2 > 1.7.4-beta.1 > 1.7.3，且 1.7.4 > 1.7.4-beta.9（正式版一发出来就提示更新）。
      
  en: >
      Single source for the app version and repo coordinates shared by self-update, release scripts and the UI. All comparisons go through parse_version: numeric parts + release flag + beta index, so 1.7.4-beta.2 > 1.7.4-beta.1 > 1.7.3 and 1.7.4 > 1.7.4-beta.9.
      
revision: fa2daeddae65f6d895d15e37638926d54fbf40bd
updated_at: "2026-12-11T13:15:16.153Z"
fingerprint: 076d4f4adf1f144fa0aa784739a5a4d741d999d8edb647aef45cfd84e21e174c
source:
  - path: "endfieldmodcontroller/version.py"
    line: 2
    end_line: 101
apis:
  - protocol: rpc
    path: "version.__version__"
    description:
      zh: >
          程序版本号 —— 自更新、发布脚本与界面比的都是这一个字符串。
          
      en: >
          The program version — the updated copies, the release scripts and the UI all compare against this one string.
          
---
