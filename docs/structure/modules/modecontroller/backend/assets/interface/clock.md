---
uid: a1c0c001
id: modecontroller.backend.assets.interface.clock
parent: modecontroller.backend.assets.interface
tags: [assets, clock]
name: {zh: "资产时钟", en: "Asset Clock"}
description:
  zh: >
      把时间收敛成三件事：纪元秒（marker 与"24 小时内试过"的戳）、备份/退役用的时间戳后缀、失败重试前的退避等待。用例层通过端口取时间，不自己摸系统时钟。
      
  en: >
      Collects the three time needs: epoch seconds (marker and rate-limit stamps), timestamp suffixes for backups/retirements, and backoff sleeps before retries. Use cases get time through a port instead of touching the system clock.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.909Z"
fingerprint: cb1df2cb51468d112792e738a68ae31f240b13c07a503a68baee849645764520
source:
  - path: "endfieldmodcontroller/assets/clock.py"
    line: 1
    end_line: 18
apis:
  - protocol: rpc
    path: "now"
    description:
      zh: >
          纪元秒
          
      en: >
          Epoch seconds
          
  - protocol: rpc
    path: "stamp"
    description:
      zh: >
          备份/退役用的时间戳后缀
          
      en: >
          Timestamp suffix for backups and retirements
          
  - protocol: rpc
    path: "sleep"
    description:
      zh: >
          退避等待
          
      en: >
          Backoff sleep
          
---
