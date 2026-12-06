---
uid: b1d11009
id: modecontroller.backend.download
parent: modecontroller.backend
tags: [download]
name: {zh: "多线下载器", en: "Multi-Line Downloader"}
description:
  zh: >
      多线下载器门面：调用方与测试按 fastnet.X 取用。顺序与判断在 usecases/net/（轮哪条线路、一条线路上怎么下、并发门禁），「怎么动手」在 net/（HTTP、分片、续传 sidecar、线路缓存、磁盘原语），端口由领域声明、adapters/net_ports.py 实现、本文件组合根注入。
      
  en: >
      Facade for the multi-line downloader. Sequencing lives in usecases/net/, mechanics in net/, ports are declared by the domain; this module is the composition root.
      
revision: b732a95e4805b350f868e1b6742c4ce84140917e
updated_at: "2026-12-06T14:01:50.943Z"
fingerprint: 8dc7a1536e397ccf546d6ca9c58d14a8fed077fa63fc6d44de5870735dce2750
source: []
---
