---
uid: b1d0a00c
id: modecontroller.backend.library.launch-env
parent: modecontroller.backend.library
tags: [launch]
name: {zh: "启动命令与环境", en: "Launch Command & Env"}
description:
  zh: >
      拼出启动所需的环境：指定导入器下的 XXMI 启动命令行，以及把 ReShade 的基准路径与 shader 搜索重定向出游戏目录的环境变量。
      
  en: >
      Build the environment a launch needs: the XXMI launcher command line for a chosen importer, and the ReShade environment variables that redirect its base path and shader search away from the game folder.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.831Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 2658
    end_line: 2679
  - path: "endfieldmodcontroller/core.py"
    line: 2682
    end_line: 2688
apis:
  - protocol: rpc
    path: "build_xxmi_launch_command"
    description:
      zh: >
          为选定的导入器拼出 XXMI 启动命令行。
          
      en: >
          Build the XXMI launcher command line for the chosen importer.
          
  - protocol: rpc
    path: "build_reshade_launch_env"
    description:
      zh: >
          拼出把 ReShade 基准路径重定向出游戏目录的环境变量。
          
      en: >
          Build the ReShade environment that redirects its base path out of the game folder.
          
---
