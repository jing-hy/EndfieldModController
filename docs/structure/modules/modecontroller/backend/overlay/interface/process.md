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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.965Z"
fingerprint: ccad3a08d01f8a8c04fe9e0ee6b643b9713713fca144e48437e3e3e2dec68400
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
