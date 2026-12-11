---
uid: a937262f
id: modecontroller.backend.config.usecases.ports
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "配置端口声明", en: "Config Port Protocols"}
description:
  zh: >
      用例层自己声明的四个 Protocol：磁盘（容错读/原子写/隔离/空壳扫描/库重叠判据）、布局（内置 XXMI、乳摇注入源）、探测（四项探测与缓存）、环境（Lite、显卡范围、大小写折叠）。接口层去实现、组合根注入 —— 用例层不认识任何实现。
      
  en: >
      The four Protocols this layer declares: files (tolerant read, atomic write, quarantine, empty-shell scan, library-overlap test), layout (built-in XXMI, jiggle source), detect (four probes and their cache), environment (Lite, GPU scope, case folding). The interface layer implements them and the composition root injects them.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.485Z"
fingerprint: fac8ca8eb7a12e63ad97851ee320a334879df19c829fd3d2b2a93f00bd6a74c2
source:
  - path: "endfieldmodcontroller/usecases/config/ports.py"
    line: 1
    end_line: 92
apis:
  - protocol: rpc
    path: "config.ports:Ports"
    description:
      zh: >
          四个端口的形状
          
      en: >
          The shape of the four ports
          
---
