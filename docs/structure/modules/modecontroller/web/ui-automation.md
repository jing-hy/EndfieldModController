---
uid: b1d0e502
id: modecontroller.web.ui-automation
parent: modecontroller.web
tags: [web, automation, accessibility]
name: {zh: "界面自动化（前端）", en: "UI Automation (frontend)"}
description:
  zh: >
      无障碍通道的前端那一半：生成可交互元素快照（带可直接使用的 CSS 选择器），并在真实 DOM 上执行点击 / 赋开关 / 赋值 / 滚动；每 300ms 向后端取一次命令。异常一律吞掉，坏掉不能拖累界面。
      
  en: >
      Frontend half of the accessibility channel: snapshots interactive elements (with usable CSS selectors) and performs click / toggle / set value / scroll on the real DOM, polling the backend every 300ms. All errors are swallowed so a broken channel cannot hurt the UI.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.657Z"
fingerprint: 2da8663d87379b232c1b6421dfb46845c2747be2d7722dfed8e8009b940851b2
source:
  - path: "frontend/src/lib/uiAutomation.js"
    line: 1
    end_line: 302
apis:
  - protocol: rpc
    path: "window.__mcUi.snapshot"
    description:
      zh: >
          返回界面快照（页面 + 可交互元素）。
          
      en: >
          Return a UI snapshot (tab + interactive elements).
          
  - protocol: rpc
    path: "window.__mcUi.act"
    description:
      zh: >
          在真实 DOM 上执行一个动作。
          
      en: >
          Run one action on the real DOM.
          
deps:
  - kind: call
    to: modecontroller.backend.shell.ui-automation
    label: {zh: "轮询命令并回传结果", en: "Poll commands, post results"}
---
