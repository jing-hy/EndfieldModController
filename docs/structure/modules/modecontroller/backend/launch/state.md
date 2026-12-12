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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.754Z"
fingerprint: ca428dd220c2403cbfabd2b22459fdc987949f9929893093a3206e2782d981a3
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
