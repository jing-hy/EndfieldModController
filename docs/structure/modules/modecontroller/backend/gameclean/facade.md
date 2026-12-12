---
uid: c7a1d001
id: modecontroller.backend.gameclean.facade
parent: modecontroller.backend.gameclean
tags: [clean]
name: {zh: "净化门面与组合根", en: "Facade & Composition Root"}
description:
  zh: >
      30 多个调用点与 12 个测试文件按名字取用的旧入口：全部常量与函数名原样导出，真正的实现在两个子包里；唯一注入端口的地方，也是 _game_running / audit / backup_and_clean / list_backups 的打桩点。
      
  en: >
      The legacy entry 30+ call sites and 12 test files use by name: every constant and function is re-exported unchanged; the real work is in the two sub-packages. The only place that injects ports, and the patch points for _game_running / audit / backup_and_clean / list_backups.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.739Z"
fingerprint: d1b090eeac8f3b1caafdbfff601ae2bcdd4ac3f7c80b661ef76192730bb006ce
source:
  - path: "endfieldmodcontroller/game_clean.py"
    line: 1
    end_line: 236
apis:
  - protocol: rpc
    path: "game_clean.injection_snapshot"
    description:
      zh: >
          游戏目录里**此刻**有哪些"原版不会有"的注入物 → 相对路径集合（不算哈希）。
          
      en: >
          Public entry injection_snapshot of Facade & Composition Root.
          
  - protocol: rpc
    path: "game_clean.auto_clean_before_launch"
    description:
      zh: >
          一键启动前的自动净化（设置页开关 `clear_game_injections_on_launch`，**默认开**）。
          
      en: >
          Public entry auto_clean_before_launch of Facade & Composition Root.
          
  - protocol: rpc
    path: "game_clean.list_backups"
    description:
      zh: >
          列出游戏目录备份（**最近的在最前**），并标出它是哪一类备份。
          
      en: >
          Public entry list_backups of Facade & Composition Root.
          
deps:
  - kind: call
    to: modecontroller.backend.gameclean.usecases.scan
    label: {zh: "审计入口", en: "Runs the audit"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.clean
    label: {zh: "净化入口", en: "Runs the purge"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.backups
    label: {zh: "列备份", en: "Lists backups"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.restore
    label: {zh: "还原与通用备份", en: "Restore & generic backup"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.prelaunch
    label: {zh: "启动前净化", en: "Pre-launch purge"}
  - kind: call
    to: modecontroller.backend.gameclean.adapter
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: reference
    to: modecontroller.backend.gameclean.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.facade
    label: {zh: "打桩点（游戏目录探测）", en: "Patch target (game dir)"}
---
