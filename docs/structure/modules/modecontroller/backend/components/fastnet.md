---
uid: b1d11009
id: modecontroller.backend.components.fastnet
parent: modecontroller.backend.components
tags: [download]
name: {zh: "多线下载器", en: "Multi-Line Downloader"}
description:
  zh: >
      多线下载器门面：调用方与测试按 fastnet.X 取用。顺序与判断在 usecases/net/（轮哪条线路、一条线路上怎么下、并发门禁），「怎么动手」在 net/（HTTP、分片、续传 sidecar、线路缓存、磁盘原语），端口由领域声明、adapters/net_ports.py 实现、本文件组合根注入。
      
  en: >
      Facade for the multi-line downloader. Sequencing lives in usecases/net/, mechanics in net/, ports are declared by the domain; this module is the composition root.
      
revision: b732a95e4805b350f868e1b6742c4ce84140917e
updated_at: "2026-12-06T13:49:28.874Z"
fingerprint: 8dc7a1536e397ccf546d6ca9c58d14a8fed077fa63fc6d44de5870735dce2750
source:
  - path: "endfieldmodcontroller/fastnet.py"
    line: 1
    end_line: 238
apis:
  - protocol: rpc
    path: "download"
    description:
      zh: >
          分块并行下载、从分片断点续传，并做线路回退（直连 → 镜像）。
          
      en: >
          Download with parallel chunks, resume from partial parts, and line fallback (direct → mirrors).
          
  - protocol: rpc
    path: "probe"
    description:
      zh: >
          探测候选线路，并记住哪条快、哪条被封。
          
      en: >
          Probe candidate lines and remember which are fast and which are blocked.
          
  - protocol: rpc
    path: "resolve_lines"
    description:
      zh: >
          为某个 URL 解出可用线路表（带缓存）。
          
      en: >
          Resolve the usable line list for a URL (cache-aware).
          
deps:
  - kind: call
    to: modecontroller.backend.components.fastnet-usecases
    label: {zh: "编排（顺序与判断）", en: "Use cases (order)"}
  - kind: call
    to: modecontroller.backend.components.fastnet-adapters
    label: {zh: "组合根注入端口", en: "Inject ports (root)"}
  - kind: call
    to: modecontroller.backend.components.fastnet-net
    label: {zh: "接口层原语", en: "Interface primitives"}
---
