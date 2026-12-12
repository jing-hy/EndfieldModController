---
uid: 9c8bb267
id: modecontroller.backend.overlay.panel.ports
parent: modecontroller.backend.overlay.panel
tags: [panel, ports]
name: {zh: "动作端口", en: "Action Ports"}
description:
  zh: >
      面板动作需要的四件外部能力：读清单文件、写用户变量、发 F10、读游戏与动作状态。
      
  en: >
      面板动作需要的四件外部能力：读清单文件、写用户变量、发 F10、读游戏与动作状态。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.676Z"
fingerprint: 31cb4f66dd10d625712295a810da734987f2fcdde968e0afe675caec76441a23
source:
  - path: "endfieldmodcontroller/usecases/panel/ports.py"
apis:
  - protocol: rpc
    path: "panel.ports.storage"
    description:
      zh: >
          清单与变量端口形状
          
      en: >
          Manifest and user-variable port shape
          
---
