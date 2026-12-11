---
uid: 5f0ab103
id: modecontroller.backend.store.interface.http
parent: modecontroller.backend.store.interface
tags: [store, gamebanana]
name: {zh: "商城请求层", en: "Store Request Layer"}
description:
  zh: >
      把一次 apiv11 请求发出去：自报身份的 UA、串行且间隔 ≥200ms、容忍 400 自带正文，并把「站点拒绝」与「连不上」翻成两类异常。
      
  en: >
      Sends one apiv11 request: identifying UA, serialised with a ≥200 ms gap, tolerant of 400 bodies, and translates a refused parameter versus an unreachable host into two error kinds.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.358Z"
fingerprint: 5ae907edf41fd246da498673b036d5b58d02f596e0e10ff9e7f15cad98580a2c
source:
  - path: "endfieldmodcontroller/store/http.py"
    line: 1
    end_line: 87
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "端点与超时", en: "Endpoints and timeouts"}
  - kind: reference
    to: modecontroller.backend.store.interface.errors
    label: {zh: "两类异常", en: "Two error kinds"}
---
