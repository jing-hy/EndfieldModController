---
uid: 2c3a70d4
id: modecontroller.backend.appupdate.usecases.channel
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "通道", en: "Channel"}
description:
  zh: >
      合法化（非法一律正式版）+ 按通道选路线。
      
  en: >
      Normalise the channel and pick the lookup route.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.466Z"
fingerprint: 74ba188fa24da87d4f6f2276944015da11e6cc73d9dd94d083c85ebae4c61cb9
source:
  - path: "endfieldmodcontroller/usecases/appupdate/channel.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.channel.channel_of"
    description:
      zh: >
          读通道并合法化。
          
      en: >
          Read and normalise the channel.
          
---
