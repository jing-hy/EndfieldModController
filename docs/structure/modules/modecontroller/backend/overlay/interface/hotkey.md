---
uid: ddc300f8
id: modecontroller.backend.overlay.interface.hotkey
parent: modecontroller.backend.overlay.interface
tags: [overlay, hotkey]
name: {zh: "全局热键循环", en: "Global Hotkey Loop"}
description:
  zh: >
      注册全局热键并跑自己的消息循环，退出时投递消息唤醒线程收工；注册失败如实返回实际换用的备用组合。
      
  en: >
      注册全局热键并跑自己的消息循环，退出时投递消息唤醒线程收工；注册失败如实返回实际换用的备用组合。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.370Z"
fingerprint: 8ea2461f37c32c3e7816b14d9c078852419d3ef59fb6efc135ee4fa88f3797a1
source:
  - path: "endfieldmodcontroller/overlay/hotkey.py"
apis:
  - protocol: rpc
    path: "overlay.hotkey.register"
    description:
      zh: >
          注册全局热键
          
      en: >
          Register the global hotkey
          
  - protocol: rpc
    path: "overlay.hotkey.run_loop"
    description:
      zh: >
          跑热键消息循环
          
      en: >
          Run the hotkey message loop
          
deps:
  - kind: call
    to: modecontroller.backend.overlay.interface.win32
    label: {zh: "调用", en: "Calls"}
---
