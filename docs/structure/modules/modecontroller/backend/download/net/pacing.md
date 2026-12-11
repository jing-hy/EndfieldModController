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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.001Z"
fingerprint: b51aea915e4ab9fa8afba73e86cbceb1a3b0a24dc80def4802ce22c418753f56
source:
  - path: "endfieldmodcontroller/net/pacing.py"
    line: 1
    end_line: 89
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "阈值", en: "Thresholds"}
---
