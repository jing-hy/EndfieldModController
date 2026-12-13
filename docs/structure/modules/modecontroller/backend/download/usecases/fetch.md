---
uid: c01a0008
id: modecontroller.backend.download.usecases.fetch
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "网页抓取", en: "Small Fetch"}
description:
  zh: >
      读一小段网页或 JSON（公告、版本号这类）：直连不通自动换镜像，读取期间每秒检查一次用户有没有点暂停，站点用错误码带正文时也别丢正文。
      
  en: >
      Reads a small page or JSON blob: line fallback when direct is dead, cancellable every second, and keeps the body even when the site answers with an error status.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.940Z"
fingerprint: 4e636df4619dfc1ee294af5d7cec2263b17ff700f23c9653e38295a77949fc62
source:
  - path: "endfieldmodcontroller/usecases/net/fetch.py"
    line: 1
    end_line: 67
apis:
  - protocol: rpc
    path: "net.fetch.fetch_text"
    description:
      zh: >
          按线路取一小段内容（HTML/JSON 这类小请求），返回 ``(最终 URL, 内容)``。
          
      en: >
          Public entry fetch_text of Small Fetch.
          
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.lines
    label: {zh: "线路顺序", en: "Line order"}
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "线路模式", en: "Line mode"}
---
