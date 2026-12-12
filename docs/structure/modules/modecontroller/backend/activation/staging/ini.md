---
uid: dda65ce3
id: modecontroller.backend.activation.staging.ini
parent: modecontroller.backend.activation.staging
tags: [activation]
name: {zh: "ini 编辑原语", en: "Ini Editing"}
description:
  zh: >
      ini 文本编辑：清掉控制流、读命名空间、按规则改写热键。
      
  en: >
      ini 文本编辑：清掉控制流、读命名空间、按规则改写热键。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.624Z"
fingerprint: 4ebee6fafd4455ecb404932068ca3293c1ac6a95f3f5ae13c825b0a996303847
source:
  - path: "endfieldmodcontroller/staging/ini.py"
apis:
  - protocol: rpc
    path: "staging.ini.lock_hotkeys"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "staging.ini.sanitize_copies"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
