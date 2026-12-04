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
      
revision: 01c9067c44c96d7124d3def7d7a09812f0339e8c
updated_at: "2026-12-04T17:00:58.127Z"
fingerprint: 0f7c1d766425e4f880f6bd217660c7f335a6324a27b86eea8c1e8949ee871f4d
source:
  - path: "endfieldmodcontroller/version.py"
    line: 2
    end_line: 262
apis:
  - protocol: rpc
    path: "version.__version__"
    description:
      zh: >
          程序版本号 —— 自更新、发布脚本与界面比的都是这一个字符串。
          
      en: >
          The program version — the updated copies, the release scripts and the UI all compare against this one string.
          
---
