---
uid: b1d0a00b
id: modecontroller.backend.library.deps-detect
parent: modecontroller.backend.library
tags: [deps]
name: {zh: "依赖发现", en: "Dependency Detection"}
description:
  zh: >
      查出某个 Mod 到底需要哪些依赖：按名字包含认出已知依赖 key，扫描 ini 正文找真正的引用（剔掉注释与内部 CommandList 引用），并报告已具备 / 缺失 / 未知。
      
  en: >
      Find out which dependencies a mod actually needs: recognise known dependency keys by name containment, scan ini text for real references (ignoring comments and internal CommandList references), and report present / missing / unknown.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.830Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2721
    end_line: 2733
  - path: "endfieldmodcontroller/core.py"
    line: 2746
    end_line: 2768
  - path: "endfieldmodcontroller/core.py"
    line: 2771
    end_line: 2781
apis:
  - protocol: rpc
    path: "dependency_key_of"
    description:
      zh: >
          从名字里认出已知依赖的 key（包含匹配、不区分大小写）。
          
      en: >
          Recognise a known dependency key from a mod's name (containment, case-insensitive).
          
  - protocol: rpc
    path: "collect_required_dependency_names"
    description:
      zh: >
          哪些依赖真被需要 —— 下载侧与激活侧**共用这一处判据**。
          
      en: >
          The single source of truth for which dependencies a set of mods actually needs.
          
  - protocol: rpc
    path: "check_dependencies"
    description:
      zh: >
          报告依赖的 required / present / missing / unknown。
          
      en: >
          Report required / present / missing / unknown dependencies.
          
deps:
  - kind: call
    to: modecontroller.backend.library.scan
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.util
    label: {zh: "调用其函数", en: "Calls its functions"}
---
