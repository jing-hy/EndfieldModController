---
uid: a1c0c005
id: modecontroller.backend.assets.interface.stamps
parent: modecontroller.backend.assets.interface
tags: [assets, stamp]
name: {zh: "资产包节流戳", en: "Bundle Fetch Stamp"}
description:
  zh: >
      资产包获取的节流戳（runtime/_update/bundle-fetch.json）：记一次尝试与结果。读不到/坏了当成没有（只该让本次多试一次），写入失败一律吞掉——它只是节流提示。
      
  en: >
      The bundle-fetch stamp (runtime/_update/bundle-fetch.json) recording one attempt and its outcome. A missing or corrupt stamp reads as absent; write failures are swallowed because it is only a throttle hint.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.655Z"
fingerprint: 31162e3f1b017bca07fc2fd465128993858330085b853b860f81f792f0cd5100
source:
  - path: "endfieldmodcontroller/assets/stamps.py"
    line: 1
    end_line: 29
apis:
  - protocol: rpc
    path: "read_stamp"
    description:
      zh: >
          读节流戳（坏了当没有）
          
      en: >
          Reads the throttle stamp, treating corruption as absent
          
  - protocol: rpc
    path: "write_stamp"
    description:
      zh: >
          写节流戳（失败吞掉）
          
      en: >
          Writes the throttle stamp, swallowing failures
          
---
