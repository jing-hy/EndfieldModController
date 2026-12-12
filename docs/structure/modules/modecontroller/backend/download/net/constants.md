---
uid: c02a0001
id: modecontroller.backend.download.net.constants
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "纯数据与模型", en: "Data and Models"}
description:
  zh: >
      阈值、默认线路表、下载报告、取消与 HTTP 状态两个异常类型、首字节魔数表、镜像可代理的主机名单。不碰网络也不碰磁盘。
      
  en: >
      Thresholds, default line table, the download report, cancellation and HTTP-status errors, magic bytes, and the mirrorable host list. No IO.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.525Z"
fingerprint: 40ef95a4b97493660ed99e81a1d559c2c5c4e269ea6f808c6ed5658d8de40297
source:
  - path: "endfieldmodcontroller/net/constants.py"
    line: 1
    end_line: 295
apis:
  - protocol: rpc
    path: "download.constants.Line"
    description:
      zh: >
          Line
          
      en: >
          Line
          
---
