---
uid: b1d10009
id: modecontroller.backend.game.injection-audit
parent: modecontroller.backend.game
tags: [inject]
name: {zh: "游戏注入审计", en: "Game Injection Audit"}
description:
  zh: >
      看清游戏目录里被注入了什么并分类：我们的 loader 代理、OptiScaler、游戏自带的 DLSS 库、还是被替换掉的系统模块 —— 然后**按类选择性停用/恢复**，而不是一删了之。
      
  en: >
      Look at what is injected into the game folder and classify it: our loader proxy, OptiScaler, the game's own DLSS libraries, or a system module that has been replaced — then disable/restore selectively instead of nuking everything.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.880Z"
fingerprint: 823334976d9cf1dc7c1df0770b9fe719ed326ebda517e29e28d8d63e92546269
source:
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1551
    end_line: 1584
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1592
    end_line: 1614
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1738
    end_line: 1802
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1806
    end_line: 1889
apis:
  - protocol: rpc
    path: "reshade_integration.audit_game_dir_injections"
    description:
      zh: >
          列清游戏目录里被注入了什么并分类：我们的 / OptiScaler / 游戏自带 / 被替换的系统模块。
          
      en: >
          List what is injected into the game folder, classified: ours / OptiScaler / game's own / replaced system module.
          
  - protocol: rpc
    path: "reshade_integration.disable_game_dir_injections"
    description:
      zh: >
          **按类**选择性停用，而不是一删了之。
          
      en: >
          Disable one injection class selectively, rather than nuking everything.
          
  - protocol: rpc
    path: "reshade_integration.optiscaler_present"
    description:
      zh: >
          装了 OptiScaler 吗（它会截获所有 NGX 调用，能把 DLSS5 饿死）。
          
      en: >
          Is OptiScaler present (it intercepts every NGX call and can starve DLSS5).
          
  - protocol: rpc
    path: "reshade_integration.native_dlss_present"
    description:
      zh: >
          游戏自带原生 DLSS 吗（是的话我们的喂帧组件就该退位）。
          
      en: >
          Does the game ship its own native DLSS (which means our feed add-on should stand down).
          
---
