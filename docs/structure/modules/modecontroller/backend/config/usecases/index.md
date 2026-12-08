---
uid: 1ea164bc
id: modecontroller.backend.config.usecases
parent: modecontroller.backend.config
tags: [config, usecases]
name: {zh: "配置用例（顺序与判断）", en: "Config Use Cases"}
description:
  zh: >
      配置的全部判断都在这一层：加载顺序、四个一次性迁移、数据根自愈、留空补齐、启动前校验、需要探测的路径规则。一个文件一件事，IO 一律走端口（本层自己声明 Protocol）。
      
  en: >
      Every config decision lives here: load order, the four one-time migrations, data-root self-healing, blank filling, pre-launch validation, and the path rules that need a probe. One file per job; all IO goes through ports this layer declares.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:32:13.461Z"
fingerprint: pending
source: []
---
