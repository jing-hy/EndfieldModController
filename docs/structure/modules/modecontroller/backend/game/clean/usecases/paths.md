---
uid: c7a1d013
id: modecontroller.backend.game.clean.usecases.paths
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "纯路径推导", en: "Pure Path Derivation"}
description:
  zh: >
      备份清单里的相对路径怎么标（子目录必须带目录名）、备份区落在哪、清单与 files 目录在哪。没有一句 IO，方便单测。
      
  en: >
      How a manifest relative path is labelled (sub-directories keep their name), where the backup area lives, where the manifest and files folder are. No IO at all.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.652Z"
fingerprint: 49c87ac2dbc6f87e4a0fe6894182a35820ac5630702ee34ec2a6d1ff65f86fe7
source:
  - path: "endfieldmodcontroller/usecases/gameclean/paths.py"
    line: 1
    end_line: 44
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.game.clean.interface.constants
    label: {zh: "备份目录名", en: "Backup dir names"}
---
