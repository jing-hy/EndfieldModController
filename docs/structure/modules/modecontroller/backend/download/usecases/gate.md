---
uid: c01a0003
id: modecontroller.backend.download.usecases.gate
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "并发门禁", en: "Parallel Gate"}
description:
  zh: >
      这一个源、这一刻允不允许开多连接：没有 token 的真实 GitHub 直连永远自己不开；慢到 1.5 MB/s 以下才放行换镜像去抢块；按连接数限流的源一律单线程。
      
  en: >
      Whether this source may open multiple connections right now: tokenless direct GitHub never boosts itself; only lines slower than 1.5 MB/s may hand over to mirror chunk-grabbing; rate-limited hosts stay single.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.509Z"
fingerprint: 649bbdbf2e9b22bbca698c38d1c196a7e7dc768788d66500b1a93945ea4e1d99
source:
  - path: "endfieldmodcontroller/usecases/net/gate.py"
    line: 1
    end_line: 111
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "读 token 结论", en: "Reads token verdict"}
  - kind: call
    to: modecontroller.backend.download.net.urls
    label: {zh: "判断真实主机", en: "Resolves host"}
---
