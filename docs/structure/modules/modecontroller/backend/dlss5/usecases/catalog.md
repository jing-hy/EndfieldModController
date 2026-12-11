---
uid: d1a50108
id: modecontroller.backend.dlss5.usecases.catalog
parent: modecontroller.backend.dlss5.usecases
tags: [dlss5]
name: {zh: "组件清单与路径", en: "Component Catalog"}
description:
  zh: >
      三个在线组件的清单是依赖页、自检、一键更新的同一份；另有可选运行库变体与目标路径计算。
      
  en: >
      The single catalog of the three online components shared by the deps page, self-check and one-click update, plus the optional runtime variant and target path arithmetic.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.324Z"
fingerprint: bdd5eb4fc405c538b7e4e705e38cf67652a949b7d554cb69bbdb2b6979bf09d2
source:
  - path: "endfieldmodcontroller/usecases/dlss5/catalog.py"
    line: 1
    end_line: 95
apis:
  - protocol: rpc
    path: "dlssnr_variant_component"
    description:
      zh: >
          按本机显卡给出可选运行库组件。
          
      en: >
          Returns the optional runtime component for this GPU, if any.
          
  - protocol: rpc
    path: "variant_target"
    description:
      zh: >
          变体的落点路径。
          
      en: >
          Target path for a runtime variant.
          
deps:
  - kind: call
    to: modecontroller.backend.dlss5.usecases.ports
    label: {zh: "端口", en: "Ports"}
  - kind: call
    to: modecontroller.backend.dlss5.interface.constants
    label: {zh: "仓库与变体表", en: "Repos and variants"}
---
