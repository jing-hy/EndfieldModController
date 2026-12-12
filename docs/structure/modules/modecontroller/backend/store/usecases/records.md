---
uid: 5f0ab202
id: modecontroller.backend.store.usecases.records
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城记录归一化与纯判断", en: "Store Records"}
description:
  zh: >
      三端点字段差异抹平（含 updated 兜底）、三档缩略图、NSFW、本地排序、分类计数、按 id 合并、详情 HTML 压成纯文本。
      
  en: >
      Flattens the three endpoints' field differences (including the updated fallback), thumbnail tiers, NSFW, local sorting, category counts, id-based merge and HTML-to-text.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.854Z"
fingerprint: 67d723ae9218f1dd7853a5f52c5e388044fe24376286f5a165cb7e0ce2d32462
source:
  - path: "endfieldmodcontroller/usecases/store/records.py"
    line: 1
    end_line: 214
apis:
  - protocol: rpc
    path: "store.records.raw_records"
    description:
      zh: >
          从列表端点响应里取记录数组（**分类端点返回裸数组**，所以两种都要认）。
          
      en: >
          Public entry raw_records of Store Records.
          
  - protocol: rpc
    path: "store.records.meta_count"
    description:
      zh: >
          站点自报的总条数（列表端点才有；分类端点是裸数组，返回 0）。
          
      en: >
          Public entry meta_count of Store Records.
          
  - protocol: rpc
    path: "store.records.preview_image"
    description:
      zh: >
          取第一张预览图（可能就是封面）。返回原始 dict，交给 `thumb_url()` 挑尺寸。
          
      en: >
          Public entry preview_image of Store Records.
          
  - protocol: rpc
    path: "store.records.thumb_url"
    description:
      zh: >
          按降级链拼缩略图 URL；全都没有才回退原图（实测确有这种图）。
          
      en: >
          Public entry thumb_url of Store Records.
          
  - protocol: rpc
    path: "store.records.is_nsfw"
    description:
      zh: >
          内容分级判据：`_sInitialVisibility == "hide"`（JASM 用同一条）。
          
      en: >
          Public entry is_nsfw of Store Records.
          
  - protocol: rpc
    path: "store.records.normalize"
    description:
      zh: >
          把列表记录归一化成界面直接可用的形状（三个端点的字段差异在这里抹平）。
          
      en: >
          Public entry normalize of Store Records.
          
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "档位与判据", en: "Tiers and criteria"}
---
