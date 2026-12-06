---
uid: b1d10005
id: modecontroller.backend.game.panel
parent: modecontroller.backend.game
tags: [panel]
name: {zh: "控制器面板部署", en: "Controller Panel Deploy"}
description:
  zh: >
      我们自己的游戏内面板：addon 二进制在哪、ReShade 会扫哪几个目录、面板能不能用、部署与清理、中文字体、退役旧版残留。⚠️ 2026-10-02 起面板不再锁 Mod 热键（改为直接发原键，见 `modecontroller.addon.vkey-inject`），`panel_info.txt` 的 `takeover` 恒为 0。 ⚠️ 2026-11-29 起统一面板默认由外部覆盖层承载（`backend.shell.overlay-host`），本 addon 仅在 `panel_backend="reshade"` 回退时部署。
      
  en: >
      Our own in-game panel: where the add-on binary lives, which directories ReShade scans, whether it can work, deploy / cleanup, its CJK font, retiring legacy copies. NOTE 2026-10-02: the panel no longer locks mod hotkeys (it sends the original key; see `modecontroller.addon.vkey-inject`), so `takeover` stays 0. NOTE 2026-11-29: the unified panel now defaults to an external overlay (`backend.shell.overlay-host`); this add-on is only deployed with `panel_backend="reshade"`.
      
revision: de7f4de3c1e9d45e01d735d2c6119a8fffbd8add
updated_at: "2026-12-06T02:34:08.881Z"
fingerprint: 823334976d9cf1dc7c1df0770b9fe719ed326ebda517e29e28d8d63e92546269
source:
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 195
    end_line: 210
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 293
    end_line: 316
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 319
    end_line: 427
apis:
  - protocol: rpc
    path: "reshade_integration.deploy_panel"
    description:
      zh: >
          把我们自己的游戏内面板 add-on 部署到 **ReShade 真的会扫**的那个目录。
          
      en: >
          Deploy our in-game panel add-on into the directory ReShade actually scans.
          
  - protocol: rpc
    path: "reshade_integration.panel_status"
    description:
      zh: >
          面板接管成功与否，它在哪，字体装了没。
          
      en: >
          Whether the panel took over, plus where it lives and whether its font is installed.
          
  - protocol: rpc
    path: "reshade_integration.cleanup_legacy_panels"
    description:
      zh: >
          退役旧版面板残留（否则会被加载两次）。
          
      en: >
          Retire legacy panel copies that would otherwise load twice.
          
---
