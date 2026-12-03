---
uid: b1d1000c
id: modecontroller.backend.game.file-locks
parent: modecontroller.backend.game
tags: [windows, file-lock, restore]
name: {zh: "文件锁持有者查询", en: "File Lock Holders"}
description:
  zh: >
      用 Windows Restart Manager 反查「哪个进程锁着游戏目录里的文件」，还原失败时点名要结束的进程。
      
  en: >
      Uses Windows Restart Manager to find which process holds a game-folder file, so restore can name the process to close.
      
revision: 866c08825ec9ae9bd57c55fad918d76001f63c6b
updated_at: "2026-12-03T16:11:49.316Z"
fingerprint: 9b8fc648a101ec91790a799c9428b2e4773953d517f48c781820ca0c2cf3d8d0
source:
  - path: "endfieldmodcontroller/winlocks.py"
apis: []
---

「还原游戏本体」失败时报 WinError 5/32 时，用它查出真正的持锁进程（PID + 映像名）。

现场：真凶是游戏目录自带的 `PlatformProcess.exe`，不在托盘、名字也不在任何名单里。
