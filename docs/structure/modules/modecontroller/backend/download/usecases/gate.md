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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.733Z"
fingerprint: 161fe0403d756d4bb26688c7e189bac9ac2966e1a7cbd851123f0dde6f436027
source:
  - path: "endfieldmodcontroller/usecases/net/gate.py"
    line: 1
    end_line: 111
apis:
  - protocol: file
    path: "gate"
    description:
      zh: >
          纯数据/配置：并发门禁；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Parallel Gate); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "读 token 结论", en: "Reads token verdict"}
  - kind: call
    to: modecontroller.backend.download.net.urls
    label: {zh: "判断真实主机", en: "Resolves host"}
---
