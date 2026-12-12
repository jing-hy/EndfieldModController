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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.727Z"
fingerprint: 430c446890e090d5595da97dda0e93baebc5a943eaae22019a18e0158b2aa65f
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
