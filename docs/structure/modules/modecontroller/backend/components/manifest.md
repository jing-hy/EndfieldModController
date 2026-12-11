---
uid: b1d11001
id: modecontroller.backend.components.manifest
parent: modecontroller.backend.components
tags: [manifest]
name: {zh: "依赖清单", en: "Dependency Manifest"}
description:
  zh: >
      运行时所需第三方件的清单：依赖描述数据类（url、sha256、安装目录、类型）、读可编辑的 dependencies.json，以及根据当前选中的 Mod 算出到底缺哪几项。
      
  en: >
      The manifest of third-party pieces the runtime needs: the spec dataclass (url, sha256, install dir, kind), loading the editable dependencies.json, and deciding which of them are missing for the currently selected mods.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.327Z"
fingerprint: 3cb54df6d0131c1afa6c55e062999ee16c1aa39b35e3e404862b89c3675b531b
source:
  - path: "endfieldmodcontroller/dependencies.py"
    line: 101
    end_line: 115
  - path: "endfieldmodcontroller/dependencies.py"
    line: 723
    end_line: 737
  - path: "endfieldmodcontroller/dependencies.py"
    line: 740
    end_line: 768
apis:
  - protocol: rpc
    path: "load_manifest"
    description:
      zh: >
          读可编辑的 dependencies.json，变成依赖描述对象。
          
      en: >
          Read the editable dependencies.json manifest into spec objects.
          
  - protocol: rpc
    path: "select_missing_dependencies"
    description:
      zh: >
          对当前选中的 Mod 来说，清单里还缺哪几项。
          
      en: >
          Which manifest entries are missing for the currently selected mods.
          
  - protocol: rpc
    path: "dependency_report"
    description:
      zh: >
          依赖页要渲染的那份依赖报告。
          
      en: >
          The dependency report the dependency page renders.
          
deps:
  - kind: call
    to: modecontroller.backend.library.usecases.deps
    label: {zh: "调用其函数", en: "Calls its functions"}
---
