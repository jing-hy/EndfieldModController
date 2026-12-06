---
uid: b1d0a009
id: modecontroller.backend.library.controller
parent: modecontroller.backend.library
tags: [controller, panel]
name: {zh: "控制器产物生成", en: "Controller Mod Generation"}
description:
  zh: >
      生成控制器自己的中转 Mod：`controller.ini`（**面板内部通道** —— F13..F24 收动作号，提交时把每个 Mod 变量**切到下一档**；全程不带任何修饰键）、逐动作的命令列表，以及节流的 `[Present]` 探针段。就是它让统一面板能驱动所有 Mod 的选项，而不必碰 Mod 自己的按键。
      
  en: >
      Generate the controller's own staged mod: `controller.ini` (the panel's **internal channel** — F13..F24 collect the action number, and commit cycles each mod variable **one step forward**; no modifier keys at all), a per-action command list, and a throttled `[Present]` probe section. This is what lets one unified panel drive every mod's options without touching the mods' own keys.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.829Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2264
    end_line: 2286
  - path: "endfieldmodcontroller/core.py"
    line: 2289
    end_line: 2495
apis:
  - protocol: rpc
    path: "generate_controller_mod"
    description:
      zh: >
          生成控制器自己的中转 Mod：controller.ini、逐动作的命令列表与面板段。
          
      en: >
          Generate the controller's own staged mod: controller.ini, per-action command lists and the panel section.
          
  - protocol: rpc
    path: "core.next_step_lines"
    description:
      zh: >
          生成“把变量切到下一档”的 if/else if/else/endif 语句（末尾回到第一个值）；面板只发动作号，谁都不用知道当前第几档。
          
      en: >
          Emit the if/else if/else/endif chain that moves a variable one step forward (wrapping). The panel sends only the action number, so nobody needs to know the current step.
          
deps:
  - kind: call
    to: modecontroller.backend.library.actions
    label: {zh: "用解析出来的动作", en: "Uses parsed actions"}
  - kind: call
    to: modecontroller.backend.library.user-vars
    label: {zh: "写 Mod 变量", en: "Writes mod variables"}
  - kind: call
    to: modecontroller.backend.library.hotkey
    label: {zh: "分配面板热键", en: "Allocates panel hotkeys"}
  - kind: call
    to: modecontroller.backend.data.ini-lint
    label: {zh: "调用其函数", en: "Calls its functions"}
---
