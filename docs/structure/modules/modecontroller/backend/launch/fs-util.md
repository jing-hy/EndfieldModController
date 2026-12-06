---
uid: b1d0d009
id: modecontroller.backend.launch.fs-util
parent: modecontroller.backend.launch
tags: [util]
name: {zh: "原子写与小工具", en: "Atomic IO & Helpers"}
description:
  zh: >
      小但吃重的小工具：只在内容变了才拷、带唯一备份的原子写文件/ini、图像进程探测、热键接管判定，以及每个启动步骤都用的日志落盘入口。
      
  en: >
      Small but load-bearing helpers: copy only when content changed, atomic file/ini writes with unique backups, image-process probing, hotkey-takeover resolution, and the append-to-log sink used by every launch step.
      
revision: 5ab3199b627be2911ff87c6a821aa7fe5c883fd6
updated_at: "2026-12-06T02:38:45.841Z"
fingerprint: 9d824279c17e964fbb529b56abe133ee75866b9c274a5a39b5d10da5c364bc76
source:
  - path: "endfieldmodcontroller/launcher.py"
    line: 32
    end_line: 50
  - path: "endfieldmodcontroller/launcher.py"
    line: 438
    end_line: 501
  - path: "endfieldmodcontroller/launcher.py"
    line: 1195
    end_line: 1213
apis:
  - protocol: rpc
    path: "_copy_if_changed"
    description:
      zh: >
          只在内容变了才拷（所有推进游戏目录的文件都走它）。
          
      en: >
          Copy only when content changed (used for every file we push into the game folder).
          
  - protocol: rpc
    path: "_write_ini_atomic"
    description:
      zh: >
          游戏目录 ini 的原子写，并只留一次 `.mc.bak` 备份。
          
      en: >
          Atomic write for game-folder inis, with a one-time .mc.bak alongside.
          
  - protocol: rpc
    path: "resolve_hotkey_takeover"
    description:
      zh: >
          判定此刻能不能接管热键（要能证明面板确实已部署）。
          
      en: >
          Decide whether hotkey takeover is allowed right now (proves the panel is really deployed).
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.game.panel
    label: {zh: "调用其函数", en: "Calls its functions"}
---
