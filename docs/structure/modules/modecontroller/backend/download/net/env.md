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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.506Z"
fingerprint: 62430ba358a590ca5b0ebdf62b4934cd8193fe6f9be9f818d43b624fed268442
source:
  - path: "endfieldmodcontroller/net/env.py"
    line: 1
    end_line: 65
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "默认请求头", en: "Default headers"}
---
