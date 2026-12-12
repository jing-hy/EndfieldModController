---
uid: a1c0c005
id: modecontroller.backend.components.assets-runtime.interface.stamps
parent: modecontroller.backend.components.assets-runtime.interface
tags: [assets, stamp]
name: {zh: "资产包节流戳", en: "Bundle Fetch Stamp"}
description:
  zh: >
      资产包获取的节流戳（runtime/_update/bundle-fetch.json）：记一次尝试与结果。读不到/坏了当成没有（只该让本次多试一次），写入失败一律吞掉——它只是节流提示。
      
  en: >
      The bundle-fetch stamp (runtime/_update/bundle-fetch.json) recording one attempt and its outcome. A missing or corrupt stamp reads as absent; write failures are swallowed because it is only a throttle hint.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.499Z"
fingerprint: 24e8990db89f0f2be6b8ce8130352d17c44f385b4bd2e830aad5f72044793ad7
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
