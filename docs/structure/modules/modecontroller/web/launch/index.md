---
uid: b1d13009
id: modecontroller.web.launch
parent: modecontroller.web
tags: [launch]
name: {zh: "启动页", en: "Launch Page"}
description:
  zh: >
      启动页（Vue）：一键启动大按钮 + 六个注入开关（与设置页共享同一份 settings 状态）+ 控制台日志框。 乳摇 / Poser 这两个是「拨动即装卸」：后端把动作结果**写回配置**并回传 `{config:{键:值}}`，前端据此回显并同步进 store —— 否则 `refreshState()` 会拿旧配置把开关弹回去（2026-10-03 用户实测「这两个按钮关不掉」）；处理期间还会忽略重复点击（装卸要动游戏目录文件）。
      
  en: >
      Launch page (Vue): one-click start button, six injection toggles sharing settings with the settings page, console log box. The jiggle-physics / Poser toggles apply-and-persist: the backend writes the result back into the config and returns it, so the switch cannot be bounced back by the old value.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.775Z"
fingerprint: 60f8ba326045571da4c7e83d71caab31b13af14174f2497769228df561e9fb54
source:
  - path: "frontend/src/pages/LaunchPage.vue"
    line: 1
    end_line: 912
deps:
  - kind: call
    to: modecontroller.backend.api.launch
    label: {zh: "跑启动流程", en: "Runs launch flow"}
  - kind: call
    to: modecontroller.backend.api.inject-guard
    label: {zh: "跑安全动作", en: "Runs safety actions"}
  - kind: reference
    to: modecontroller.web.bridge
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.dialogs
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.state
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.web.log
    label: {zh: "导入并使用", en: "Imports and uses"}
---
