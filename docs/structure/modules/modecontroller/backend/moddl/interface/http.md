---
uid: f954f638
id: modecontroller.backend.moddl.interface.http
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "网络取数", en: "HTTP Fetches"}
description:
  zh: >
      取 JSON（宽松解析 + 超时 + 取消）。
      
  en: >
      Fetch JSON with tolerant parsing, timeout and cancel.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddownload/http.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.http.get_json"
    description:
      zh: >
          取 JSON。
          
      en: >
          Fetch JSON.
          
---
