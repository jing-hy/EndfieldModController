---
uid: 7c41e0a3
id: modecontroller.web.overlay
parent: modecontroller.web
tags: [panel, overlay, frontend]
name: {zh: "面板前端", en: "Overlay UI"}
description:
  zh: >
      游戏内覆盖层的前端：独立的单文件构建（web/dist/overlay/overlay.html）+ 自有样式。页面底色放在非 scoped 的 base.css（tokens.css 给 body 的不透明底色会把面板圆角吃掉）；整块面板都能拖（.ov-body 滚动区与按钮除外）。Mod 分组、每个动作一行（整行可点，右侧显示当前档位）；不能切换的动作灰显并写明原因；失败只在面板内提示，不弹系统框。
      
  en: >
      The in-game overlay frontend: its own single-file build plus dedicated styles. The page background lives in the non-scoped base.css (tokens.css paints an opaque body that would square off the corners); the whole panel drags except the .ov-body scroller and buttons. Mod groups with one row per action; unsupported actions grey out with a reason; failures stay inside the panel.
      
revision: 01c9067c44c96d7124d3def7d7a09812f0339e8c
updated_at: "2026-12-04T17:00:58.160Z"
fingerprint: 6bf26c0e1bd6246690b120f44199bb19f65ed9db906612d40dc0e03f22287f00
source:
  - path: "frontend/overlay.html"
    line: 1
    end_line: 25
  - path: "frontend/vite.overlay.config.js"
    line: 1
    end_line: 30
  - path: "frontend/src/overlay/main.js"
    line: 1
    end_line: 26
  - path: "frontend/src/overlay/base.css"
    line: 29
    end_line: 96
  - path: "frontend/src/overlay/bridge.js"
    line: 1
    end_line: 40
  - path: "frontend/src/overlay/OverlayApp.vue"
    line: 1
    end_line: 366
  - path: "frontend/src/overlay/overlay.css"
    line: 1
    end_line: 566
apis:
  - protocol: rpc
    path: "window.pywebview.api"
    description:
      zh: >
          覆盖层唯一的后端入口（只暴露面板相关方法）。
          
      en: >
          The overlay window only exposes panel methods here.
          
  - protocol: file
    path: "web/dist/overlay/overlay.html"
    description:
      zh: >
          构建产物（viteSingleFile，约 95 KB）。
          
      en: >
          Build artifact (viteSingleFile, about 95 KB).
          
deps:
  - kind: call
    to: modecontroller.backend.shell.overlay-host
    label: {zh: "调覆盖层 js_api", en: "Calls the overlay js_api"}
---
