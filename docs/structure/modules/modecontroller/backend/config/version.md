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
      
revision: d7a2fdc968393f67e34409fb13eee54b1bda3cdc
updated_at: "2026-12-04T17:08:26.742Z"
fingerprint: 8a4989c2aab742b1b4be1bbad4cf0107e3a92ebf3caa893b1b9f7250cf1afae4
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
