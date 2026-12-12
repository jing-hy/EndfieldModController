---
uid: 3a7c9e21
id: modecontroller.backend.store.usecases.installed
parent: modecontroller.backend.store.usecases
tags: [store, library]
name: {zh: "商城「已安装」判据（按库中现有 Mod）", en: "Store Installed Verdict (current library)"}
description:
  zh: >
      把库中现有 Mod 归成两份查表（香蕉网 id / 规范化名字），据此判「已安装」与「有更新」；id 优先、名字兜底，本地时间取不到时不判有更新。
      
  en: >
      Indexes the current library into two lookups (GameBanana id / normalized name) to decide installed / update-available; id first, name fallback, and no update verdict without a known local time.
      
revision: ba25faff386a2e782de9a5920aaef53c9a298a53
updated_at: "2026-12-12T05:02:24.372Z"
fingerprint: 061bafa094f7a1dd708d0415dcb8e76aa84a7bbb3bb8852c7b50835ec903473d
source:
  - path: "endfieldmodcontroller/usecases/store/installed.py"
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.store.usecases.updates
    label: {zh: "下载时间解析", en: "Download-time parsing"}
---
