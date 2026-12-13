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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T16:07:55.391Z"
fingerprint: a886219917aefa413124d54c620029edd58528db266334024113a1f1ca52b0d5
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
