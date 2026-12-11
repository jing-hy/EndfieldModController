---
uid: f59df534
id: modecontroller.backend.overlay
parent: modecontroller.backend
tags: [overlay, panel, window, hotkey]
name: {zh: "游戏内覆盖层面板", en: "In-Game Overlay Panel"}
description:
  zh: >
      游戏里那块统一面板的全部后端：一个半透明圆角、不进任务栏的置顶窗口（显隐、拖动、圆角、DPI 都由这里算），加上面板里那一排可点动作（读清单 → 算下一档 → 写进 ini → 合并一次重载）。建窗有门禁：只有本次从管理器启动、且进程里真注入了 EFMI 才建窗。窗口宿主与面板动作是两件事，各自一个子域。
      
  en: >
      Everything behind the in-game panel: a translucent, rounded, top-most window kept out of the taskbar (show/hide, drag, rounding, DPI all decided here), plus the row of tappable actions (read manifest, advance one option, write it back, coalesce one reload). Creation is gated on being launched by the manager and EFMI actually injected. The window host and the panel actions are separate sub-domains.
      
revision: 7fd38af95c673e35548c73bb14427d9eadf759e9
updated_at: "2026-12-11T18:03:19Z"
fingerprint: pending
source: []
---
