---
uid: 72fe675a
id: modecontroller.backend.appupdate.adapters
parent: modecontroller.backend.appupdate
tags: [refactor-v2]
name: {zh: "自更新端口实现", en: "Self Update Port Adapters"}
description:
  zh: >
      七个端口的薄转发（零判断）；门面旧打桩点由组合根注入当前属性。
      
  en: >
      Thin forwarding for seven ports; the facade's legacy stub points are injected by the composition root.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.463Z"
fingerprint: 34806377fa7262167f1544ac0157afb8cff193d155410d60e5a96cb91134d63b
source:
  - path: "endfieldmodcontroller/adapters/appupdate_ports.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.adapters.build_ports"
    description:
      zh: >
          组合根：造一组端口实现。
          
      en: >
          Composition root: build one port set.
          
---
