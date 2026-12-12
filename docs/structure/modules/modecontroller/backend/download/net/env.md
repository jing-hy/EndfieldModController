---
uid: c02a0003
id: modecontroller.backend.download.net.env
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "本机环境", en: "Host Environment"}
description:
  zh: >
      下载代理取哪一条（用户填的、环境变量、系统代理），以及本机到底有没有可用的 GitHub token。
      
  en: >
      Which proxy to use (user setting, env var, system proxy) and whether this machine has a usable GitHub token.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.728Z"
fingerprint: 62430ba358a590ca5b0ebdf62b4934cd8193fe6f9be9f818d43b624fed268442
source:
  - path: "endfieldmodcontroller/net/env.py"
    line: 1
    end_line: 65
apis:
  - protocol: rpc
    path: "net.env.set_proxy"
    description:
      zh: >
          设置下载用的代理（`http://127.0.0.1:7890` 这种；留空 = 回到自动判断）。
          
      en: >
          Public entry set_proxy of Host Environment.
          
  - protocol: rpc
    path: "net.env.get_proxy"
    description:
      zh: >
          当前生效的代理：用户填的 → 环境变量 → 系统代理 → 空（直连）。
          
      en: >
          Public entry get_proxy of Host Environment.
          
  - protocol: rpc
    path: "net.env.proxy_in_use"
    description:
      zh: >
          给界面/日志用：现在到底走不走代理、走哪条。
          
      en: >
          Public entry proxy_in_use of Host Environment.
          
  - protocol: rpc
    path: "net.env.probe_github_token"
    description:
      zh: >
          本机有没有可用的 GitHub token（进程环境或 Windows 用户级环境变量）。
          
      en: >
          Public entry probe_github_token of Host Environment.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "默认请求头", en: "Default headers"}
---
