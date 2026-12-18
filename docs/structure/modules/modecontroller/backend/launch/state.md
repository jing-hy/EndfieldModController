---
uid: 29005d09
id: modecontroller.backend.launch.state
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "启动阶段状态", en: "Launch Stage State"}
description:
  zh: >
      启动阶段的展示状态（界面轮询）与日志出口；只写内存、不做判断。
      
  en: >
      Launch stage status for the UI and the log outlet.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.748Z"
fingerprint: be3b9e2d606dffa53abbb9384d5ca2adb341be4eedb776d5e8e4c1c955ab1788
source:
  - path: "endfieldmodcontroller/launch/state.py"
    line: 1
    end_line: 50
apis:
  - protocol: rpc
    path: "launch.state.set_launch_stage"
    description:
      zh: >
          记录"一键启动**当前走到哪一步**"，供界面显示进度（2026-10-07 用户要求）。
          
      en: >
          Public entry set_launch_stage of Launch Stage State.
          
  - protocol: rpc
    path: "launch.state.current_launch_stage"
    description:
      zh: >
          给 `api.get_state()` 用：当前阶段文案 + 开始时刻（空 = 没在启动 / 已过期）。
          
      en: >
          Public entry current_launch_stage of Launch Stage State.
          
  - protocol: rpc
    path: "launch.state.elevated_start_hint"
    description:
      zh: >
          告诉用户「怎么用管理员身份重开本程序」。
          
      en: >
          Public entry elevated_start_hint of Launch Stage State.
          
---
