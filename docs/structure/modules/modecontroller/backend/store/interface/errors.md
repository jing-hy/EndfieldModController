---
uid: 5f0ab102
id: modecontroller.backend.store.interface.errors
parent: modecontroller.backend.store.interface
tags: [store, gamebanana]
name: {zh: "商城错误契约", en: "Store Errors"}
description:
  zh: >
      两个对外错误：连不上（提示检查 VPN）与参数被拒（不该重试）。接口层抛、用例层按纯数据 import、界面层翻成人话。
      
  en: >
      The two public errors: unreachable (tell the user to check the VPN) and bad request (never retry). Raised by the interface layer, imported as pure data by the use cases.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.568Z"
fingerprint: 54e8eb90550176ab80b362d5f8e63595694261ff23ebd2196b66fd6d107cdd27
source:
  - path: "endfieldmodcontroller/store/errors.py"
    line: 1
    end_line: 19
apis:
  - protocol: rpc
    path: "store.errors.StoreUnreachable"
    description:
      zh: >
          StoreUnreachable
          
      en: >
          StoreUnreachable
          
---
