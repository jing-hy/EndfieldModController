---
uid: 5f0a0001
id: modecontroller.backend.store
parent: modecontroller.backend
tags: [store, gamebanana, download]
name: {zh: "Mod 商城与下载队列", en: "Mod Store & Download Queue"}
description:
  zh: >
      程序内的 Mod 商城与下载任务模型。拆包后（2026-12-08）商城分三层：门面与组合根只注入端口；用例层决定「拉哪几页、残缺怎么合并、图片什么时候算就绪」；接口层提供端点常量、请求层、缓存落点与本地只读图片服务，端口由适配器薄转发。只消费站点的元数据与链接，不镜像、不再分发任何文件；下载任务整形仍由 tasks 承担。
      
  en: >
      In-app mod store and download-task model. Since the 2026-12-08 split the store has three layers: a facade/composition root that only injects ports, use cases that decide which pages to fetch, how to merge an incomplete result and when images are ready, and an interface layer of endpoint constants, requests, cache paths and the local read-only image server, forwarded by port adapters. Consumes metadata and links only; the download-task shaping still lives in tasks.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.581Z"
fingerprint: cbb669fb76400347a5a2b1dc81c77ec962d84ad76033922187f630180e44d060
source:
  - path: "endfieldmodcontroller/modstore.py"
    line: 1
    end_line: 191
  - path: "endfieldmodcontroller/downloads.py"
    line: 1
    end_line: 273
---
