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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.710Z"
fingerprint: 92ef52fa8285599e4f9bd1ff6e52bea2484819fe26c9cdb0919ef87cfdeb5aaa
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
