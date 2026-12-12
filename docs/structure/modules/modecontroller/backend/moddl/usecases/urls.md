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
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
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
