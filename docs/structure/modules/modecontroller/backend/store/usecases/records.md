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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.585Z"
fingerprint: 124aa76f19afee291a87b3b1fe32d9cf0c1042c38d23543c40a56a1f169c210d
source:
  - path: "endfieldmodcontroller/usecases/store/records.py"
    line: 1
    end_line: 214
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "档位与判据", en: "Tiers and criteria"}
---
