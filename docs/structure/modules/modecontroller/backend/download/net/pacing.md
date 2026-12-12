---
uid: c02a0005
id: modecontroller.backend.download.net.pacing
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "节奏控制", en: "Pacing"}
description:
  zh: >
      单次读多少字节（决定点暂停后多久真停）、多久没数据算断流、开几条连接、速度换算、重试前把没落盘的字节扣回去。
      
  en: >
      How many bytes per read (this is the pause latency), the stall window, thread count, speed math, and discarding unflushed bytes before a retry.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.730Z"
fingerprint: b51aea915e4ab9fa8afba73e86cbceb1a3b0a24dc80def4802ce22c418753f56
source:
  - path: "endfieldmodcontroller/net/pacing.py"
    line: 1
    end_line: 89
apis:
  - protocol: rpc
    path: "net.pacing.recommended_threads"
    description:
      zh: >
          按体积给并发数。
          
      en: >
          Public entry recommended_threads of Pacing.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "阈值", en: "Thresholds"}
---
