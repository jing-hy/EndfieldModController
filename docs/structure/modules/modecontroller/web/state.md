---
uid: b1d13001
id: modecontroller.web.state
parent: modecontroller.web
tags: [ui]
name: {zh: "状态与小工具", en: "UI State & Helpers"}
description:
  zh: >
      前端全局状态（Vue reactive）：get_state 结果、当前页签（支持 hash 深链与 last_tab）、主题读写。
      
  en: >
      Frontend global state: get_state payload, current tab (hash deep-link + last_tab), theme persistence.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.019Z"
fingerprint: 0df2a31a63bf8174661776dd065f7642da7caf1a47302f191595a58cf92d66cc
source:
  - path: "frontend/src/store.js"
    line: 1
    end_line: 223
apis:
  - protocol: rpc
    path: "web.escapeHtml"
    description:
      zh: >
          在拼进 innerHTML 之前转义不可信文本（Mod 名、分组、id、路径）。
          
      en: >
          Escape untrusted text before it reaches innerHTML (mod names, groups, ids, paths).
          
  - protocol: rpc
    path: "web.$"
    description:
      zh: >
          全脚本都在用的 `getElementById` 简写。
          
      en: >
          The tiny getElementById shorthand the whole script uses.
          
  - protocol: rpc
    path: "web.sanitizeSelection"
    description:
      zh: >
          启动前把已经不在的选中 id 剔掉。
          
      en: >
          Drop selection ids that no longer exist before a launch.
          
deps:
  - kind: reference
    to: modecontroller.web.bridge
    label: {zh: "导入并使用", en: "Imports and uses"}
---
