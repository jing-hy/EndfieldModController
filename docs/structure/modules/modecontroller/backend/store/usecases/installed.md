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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.853Z"
fingerprint: 061bafa094f7a1dd708d0415dcb8e76aa84a7bbb3bb8852c7b50835ec903473d
source:
  - path: "endfieldmodcontroller/usecases/store/installed.py"
apis:
  - protocol: rpc
    path: "store.installed.name_key"
    description:
      zh: >
          跨来源的名字比对键：**只留小写字母、数字与汉字**（空格/标点/连字符都不算）。
          
      en: >
          Public entry name_key of Store Installed Verdict (current library).
          
  - protocol: rpc
    path: "store.installed.installed_source_ok"
    description:
      zh: >
          这一条能不能**按香蕉网编号**认（判据只此一处）。
          
      en: >
          Public entry installed_source_ok of Store Installed Verdict (current library).
          
  - protocol: rpc
    path: "store.installed.installed_time"
    description:
      zh: >
          本地这份是什么时候下的：优先 download-info 里的时间，没有就退回**目录时间**。
          
      en: >
          Public entry installed_time of Store Installed Verdict (current library).
          
  - protocol: rpc
    path: "store.installed.build_rows"
    description:
      zh: >
          接口层读好的事实（每个 Mod 一条）→ 商城匹配用的名单行。
          
      en: >
          Public entry build_rows of Store Installed Verdict (current library).
          
  - protocol: rpc
    path: "store.installed.folder_name"
    description:
      zh: >
          路径的最后一段（反斜杠与正斜杠都认；空串返回空串 —— 用例层不碰 pathlib）。
          
      en: >
          Public entry folder_name of Store Installed Verdict (current library).
          
  - protocol: rpc
    path: "store.installed.row_names"
    description:
      zh: >
          这一行参与名字匹配的所有原始名字（接口层填 `names`，这里去空去重）。
          
      en: >
          Public entry row_names of Store Installed Verdict (current library).
          
deps:
  - kind: reference
    to: modecontroller.backend.store.usecases.updates
    label: {zh: "下载时间解析", en: "Download-time parsing"}
---
