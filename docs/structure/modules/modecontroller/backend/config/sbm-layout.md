---
uid: a42474f6
id: modecontroller.backend.config.sbm-layout
parent: modecontroller.backend.config
tags: [sbm, layout]
name: {zh: "乳摇注入源布局", en: "Jiggle Source Layout"}
description:
  zh: >
      乳摇载荷放哪、部署源候选怎么排、挑第一个存在的 —— 与乳摇模块共用同一份。拆出来是因为配置的一次性迁移要问注入源里有没有插件本体，而以前要靠 config 在函数内 import secondary_motion 才拿得到；两个模块互相 import、靠延迟导入压着。现在环消失、实现只有一份。
      
  en: >
      Where the jiggle payloads live, how the deploy sources are ordered, and pick-the-first-existing — shared with the jiggle module. It exists because the config migration must ask whether the plugin is available, which used to need a function-local import of secondary_motion; the two modules imported each other and only a deferred import hid it. Now the cycle is gone and there is one copy.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.688Z"
fingerprint: 4df14b56227076123f69dc8d6ba2921ea14c6cc92262e0efea8b180f25d39ce4
source:
  - path: "endfieldmodcontroller/sbm_sources.py"
    line: 1
    end_line: 97
apis:
  - protocol: rpc
    path: "sbm_sources:injection_source"
    description:
      zh: >
          注入源里那份插件（没有则 None）
          
      en: >
          The plugin in the source, or None
          
  - protocol: rpc
    path: "sbm_sources:source_candidates"
    description:
      zh: >
          候选源按顺序过滤成存在的目录
          
      en: >
          Filter ordered candidates to dirs
          
---
