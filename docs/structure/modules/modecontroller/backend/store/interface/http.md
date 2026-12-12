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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.849Z"
fingerprint: 074dac501e07f2cac1c64fced75ab0a1c477cb431bd573971242bb211a4609da
source:
  - path: "endfieldmodcontroller/store/http.py"
    line: 1
    end_line: 87
apis:
  - protocol: rpc
    path: "store.http.user_agent"
    description:
      zh: >
          自报身份的 UA（站点在 Cloudflare 后面，伪装浏览器既没必要也不礼貌）。
          
      en: >
          Public entry user_agent of Store Request Layer.
          
  - protocol: rpc
    path: "store.http.build_url"
    description:
      zh: >
          拼端点 URL。
          
      en: >
          Public entry build_url of Store Request Layer.
          
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "端点与超时", en: "Endpoints and timeouts"}
  - kind: reference
    to: modecontroller.backend.store.interface.errors
    label: {zh: "两类异常", en: "Two error kinds"}
---
