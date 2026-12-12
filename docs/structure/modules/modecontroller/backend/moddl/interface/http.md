---
uid: f954f638
id: modecontroller.backend.moddl.interface.http
parent: modecontroller.backend.moddl.interface
tags: [refactor-v2]
name: {zh: "网络取数", en: "HTTP Fetches"}
description:
  zh: >
      取 JSON（宽松解析 + 超时 + 取消）。
      
  en: >
      Fetch JSON with tolerant parsing, timeout and cancel.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.775Z"
fingerprint: 605e1534eea9d19752afc94de498d4e5118993657f6970fd7a1e1d2c2d872938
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
