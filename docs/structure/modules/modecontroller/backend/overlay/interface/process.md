---
uid: 8e0553a5
id: modecontroller.backend.overlay.interface.process
parent: modecontroller.backend.overlay.interface
tags: [overlay, process]
name: {zh: "进程模块采样", en: "Process Module Sampling"}
description:
  zh: >
      读游戏进程里加载的 d3d11.dll 是否不是系统目录那两份——这是“真的注入了”的硬证据，也是建窗门禁的一半。
      
  en: >
      读游戏进程里加载的 d3d11.dll 是否不是系统目录那两份——这是“真的注入了”的硬证据，也是建窗门禁的一半。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.545Z"
fingerprint: a4eb9c4e5ba45eb28b54f7f94cbb2798fc0fe19c43acbd2bbe3b820f1eab805b
source:
  - path: "endfieldmodcontroller/overlay/process.py"
apis:
  - protocol: rpc
    path: "overlay.process.injected_in_process"
    description:
      zh: >
          进程里有没有注入的 d3d11
          
      en: >
          Whether the process loaded an injected d3d11
          
---
