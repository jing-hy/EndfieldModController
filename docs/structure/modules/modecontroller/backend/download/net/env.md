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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.001Z"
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
