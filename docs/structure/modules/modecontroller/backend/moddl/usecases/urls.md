---
uid: 871d17a6
id: modecontroller.backend.moddl.usecases.urls
parent: modecontroller.backend.moddl.usecases
state: planned
tags: [refactor-v2]
name: {zh: "地址清洗", en: "URL Cleaning"}
description:
  zh: >
      只收 http/https、去重保序、文件名推断与超长截断。
      
  en: >
      Accept only http/https, dedupe keeping order, derive file names and truncate long ones.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.536Z"
fingerprint: 508fd6571dec403d37360b165bccd1b4eb81bc9ff597d5566052f47c7f99e5b1
source:
  - path: "endfieldmodcontroller/usecases/moddl/urls.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.urls.parse_urls"
    description:
      zh: >
          清洗地址。
          
      en: >
          Clean URLs.
          
---
