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
      
revision: 12ec177fe78279cdd8c6e3c25f65e8a926c10714
updated_at: "2026-12-06T05:26:52.999Z"
fingerprint: ef0756390964b90ed07f130fad090b46b83b8124fcc183d7c2263402f1825377
source:
  - path: "frontend/overlay.html"
    line: 1
    end_line: 25
  - path: "frontend/vite.overlay.config.js"
    line: 1
    end_line: 29
  - path: "frontend/src/overlay/main.js"
    line: 1
    end_line: 20
  - path: "frontend/src/overlay/base.css"
    line: 1
    end_line: 29
  - path: "frontend/src/overlay/bridge.js"
    line: 1
    end_line: 38
  - path: "frontend/src/overlay/OverlayApp.vue"
    line: 1
    end_line: 355
  - path: "frontend/src/overlay/overlay.css"
    line: 1
    end_line: 547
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
  - kind: reference
    to: modecontroller.web.theme
    label: {zh: "复用同一套样式令牌", en: "Reuses the same style tokens"}
---
