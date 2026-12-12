---
uid: e1106442
id: modecontroller.backend.shell.interface.temp
parent: modecontroller.backend.shell.interface
tags: [shell]
name: {zh: "临时目录清理", en: "Temp Cleanup"}
description:
  zh: >
      清掉 %TEMP% 里上次没删掉的 _MEI* 目录，并摘掉 onefile 塞进本进程的环境变量（一处修全部）。
      
  en: >
      清掉 %TEMP% 里上次没删掉的 _MEI* 目录，并摘掉 onefile 塞进本进程的环境变量（一处修全部）。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.843Z"
fingerprint: 6532f838e398b17becc93cbd37fd1114638d89457811599b0a0a161c1f6f0023
source:
  - path: "endfieldmodcontroller/shell/temp.py"
apis:
  - protocol: rpc
    path: "shell.temp.cleanup_stale_mei_dirs"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "shell.temp.drop_leaked_env"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
