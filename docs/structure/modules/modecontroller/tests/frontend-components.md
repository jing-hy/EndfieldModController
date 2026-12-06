---
uid: b1d1ab04
id: modecontroller.tests.frontend-components
parent: modecontroller.tests
tags: [tests, web]
name: {zh: "前端组件导入测试", en: "Front-end Component Import Tests"}
description:
  zh: >
      静态检查：模板里用到的每个组件标签都必须 import。Vue 对未解析的标签**静默跳过**（页面上什么都不渲染，而 ref 拿到的是 DOM 元素而不是组件实例，调方法直接 `openFor is not a function`）—— 正是「更改角色归属点了没反应」的真因（服装页那个归类弹窗从来没 import，辅助页有）。顺带抓出同一页 `<Badge>` 也漏了 import。
      
  en: >
      Static check that every component tag used in a template is actually imported. Vue silently treats an unresolved tag as a custom element: nothing renders, and a template ref hands back a DOM element instead of the component instance (calling its methods throws `openFor is not a function`) — which is exactly the "change character assignment does nothing" bug.
      
revision: 6877f370e110c021365292a8e35090e6a02b7894
updated_at: "2026-12-06T04:42:08.981Z"
fingerprint: 5f50635ada39cc25ef362aee6293b5a299b5d64175876088776f078cd9034d4e
source:
  - path: "tests/test_frontend_components.py"
    line: 1
    end_line: 114
apis: []
deps:
  - kind: dataflow
    to: modecontroller.web
    label: {zh: "静态读前端源码", en: "Reads front-end sources"}
---
