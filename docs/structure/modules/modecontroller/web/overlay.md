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
      
revision: 254deb2eeb2758ff03ba62e6dc6c8e5f0a3ec624
updated_at: "2026-11-29T10:29:22.514Z"
fingerprint: bd5bb3a3d99e60e8dfa30389688fe3ddcb3eda8e871b43d075063b1a0de34b02
source:
  - path: "frontend/overlay.html"
    line: 26
    end_line: 70
  - path: "frontend/vite.overlay.config.js"
    line: 29
    end_line: 96
  - path: "frontend/src/overlay/main.js"
    line: 17
    end_line: 42
  - path: "frontend/src/overlay/bridge.js"
    line: 38
    end_line: 119
  - path: "frontend/src/overlay/OverlayApp.vue"
    line: 343
    end_line: 884
  - path: "frontend/src/overlay/overlay.css"
    line: 545
    end_line: 1408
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
