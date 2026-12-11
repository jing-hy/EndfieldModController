---
uid: b1d0d006
id: modecontroller.backend.launch.efmi-globals
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "EFMI 全局变量", en: "EFMI Globals"}
description:
  zh: >
      EFMI d3dx.ini 的全局变量与早加载纠正。
      
  en: >
      EFMI d3dx.ini global keys and early-include correction.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.351Z"
fingerprint: dba550cb3c8a28c5f8be16a8026b260ae36a4c43f34aac108a4470f274d60d95
source:
  - path: "endfieldmodcontroller/launch/efmi_globals.py"
    line: 1
    end_line: 223
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
---
