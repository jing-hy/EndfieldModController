---
uid: b1d14009
id: modecontroller.scripts.upload-assets
parent: modecontroller.scripts
tags: [release]
name: {zh: "上传 Release 附件", en: "Upload Release Assets"}
description:
  zh: >
      上传那两个 Release 附件，并绕开本机网络的坑：先用 DoH 拿到 GitHub 真实 IP，再用 curl --resolve 发送，避免上传死在 DNS 污染上；逐文件报 HTTP 状态与耗时。
      
  en: >
      Upload the two release assets, working around this network: resolve the real GitHub IP over DoH, then send with curl --resolve so the upload does not die on a hijacked DNS answer; reports per-file HTTP status and timing.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.575Z"
fingerprint: 89dd7b5039ec0482d1683679a061c761538a9875ea7f45394cb79be1fa4759e1
source:
  - path: "scripts/upload_release_assets.py"
    line: 1
    end_line: 298
apis:
  - protocol: rpc
    path: "scripts.upload_release_assets"
    description:
      zh: >
          上传那两个 Release 附件，并绕开本机网络：DoH 查真实 IP + `curl --resolve` 发送。
          
      en: >
          Upload the two release assets over this network by resolving GitHub's real IP via DoH and sending with curl --resolve.
          
deps:
  - kind: call
    to: modecontroller.scripts.push
    label: {zh: "用 GitHub API", en: "Uses GitHub API"}
  - kind: call
    to: modecontroller.scripts.prepare-release
    label: {zh: "用切好的附件", en: "Uses cut assets"}
---
