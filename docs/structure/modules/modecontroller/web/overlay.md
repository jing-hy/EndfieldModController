---
uid: 7c41e0a3
id: modecontroller.web.overlay
parent: modecontroller.web
tags: [panel, overlay, frontend]
name: {zh: "面板前端", en: "Overlay UI"}
description:
  zh: >
      游戏内覆盖层的前端：独立的单文件构建（web/dist/overlay/overlay.html）+ 自有样式。角色 chip、Mod 分组、每个动作一行（整行可点，右侧显示当前档位）；不能切换的动作灰显并写明原因；失败只在面板内提示，不弹系统框（弹框会穿透到游戏画面）。
      
  en: >
      Front-end of the in-game overlay: a separate single-file build (web/dist/overlay/overlay.html) with its own styling. Character chips, then mod groups, then one row per action (whole row clickable, current option shown on the right); unsupported actions are dimmed with a stated reason; failures surface inside the panel only, never as system dialogs (which would punch through the game frame).
      
revision: 701b6f70213545670d5aad934e15f5f407a987f0
updated_at: "2026-11-29T09:24:09.520Z"
fingerprint: bd5bb3a3d99e60e8dfa30389688fe3ddcb3eda8e871b43d075063b1a0de34b02
source:
  - path: "frontend/overlay.html"
    line: 1
    end_line: 20
  - path: "frontend/vite.overlay.config.js"
    line: 1
    end_line: 40
  - path: "frontend/src/overlay/main.js"
    line: 1
    end_line: 10
  - path: "frontend/src/overlay/bridge.js"
    line: 1
    end_line: 45
  - path: "frontend/src/overlay/OverlayApp.vue"
    line: 1
    end_line: 200
  - path: "frontend/src/overlay/overlay.css"
    line: 1
    end_line: 320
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
