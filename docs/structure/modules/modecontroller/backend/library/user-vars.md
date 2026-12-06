---
uid: b1d0a00a
id: modecontroller.backend.library.user-vars
parent: modecontroller.backend.library
tags: [vars]
name: {zh: "d3dx 持久变量", en: "Persisted Variables"}
description:
  zh: >
      定位并编辑 d3dx_user.ini（3DMigoto 的持久变量文件），让程序能读出“当前哪些 Mod 选项是开着的”并在下次启动时预选，同时保证命名空间化的键名格式正确。
      
  en: >
      Locate and edit d3dx_user.ini — 3DMigoto's persisted variables — so the program can read which mod options are currently on and pre-select them next launch, with correct namespaced key formatting.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.832Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2502
    end_line: 2503
  - path: "endfieldmodcontroller/core.py"
    line: 2516
    end_line: 2617
  - path: "endfieldmodcontroller/core.py"
    line: 2640
    end_line: 2651
apis:
  - protocol: rpc
    path: "locate_d3dx_user_ini"
    description:
      zh: >
          定位本次部署的 d3dx_user.ini（3DMigoto 的持久变量文件）。
          
      en: >
          Locate d3dx_user.ini (3DMigoto's persisted variables) for this deployment.
          
  - protocol: rpc
    path: "read_user_var"
    description:
      zh: >
          读一个持久变量当前的值。
          
      en: >
          Read a persisted variable's current value.
          
  - protocol: rpc
    path: "set_user_var"
    description:
      zh: >
          写一个持久变量，并保证命名空间化的键名格式正确。
          
      en: >
          Write a persisted variable, keeping the namespaced key format correct.
          
---
