---
uid: b1d0a006
id: modecontroller.backend.library.actions
parent: modecontroller.backend.library
tags: [actions]
name: {zh: "动作与选项解析", en: "Action & Option Parsing"}
description:
  zh: >
      把 Mod 的可切换选项从 ini 里读出来：解析 [Key*] 循环与命令列表成带 wire id 的动作，把标签人性化，按公共前缀给长选项列表分组，并写出面板消费的动作队列。
      
  en: >
      Read a mod's switchable options out of its ini: parse [Key*] cycles and command lists into actions with wire ids, humanise their labels, group long option lists by common prefix, and write the action queue the panel consumes.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.828Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 1601
    end_line: 1765
  - path: "endfieldmodcontroller/core.py"
    line: 2620
    end_line: 2622
apis:
  - protocol: rpc
    path: "parse_mod_actions"
    description:
      zh: >
          把 Mod 的可切换选项解析成带 wire id 与标签的动作。
          
      en: >
          Parse a mod's switchable options into actions with wire ids and labels.
          
  - protocol: rpc
    path: "write_action_queue"
    description:
      zh: >
          写出游戏内面板要读的动作队列。
          
      en: >
          Write the action queue the in-game panel consumes.
          
deps:
  - kind: call
    to: modecontroller.backend.library.ini-parse
    label: {zh: "先解析 ini", en: "Parses the ini first"}
  - kind: call
    to: modecontroller.backend.library.util
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.user-vars
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "调用其函数", en: "Calls its functions"}
---
