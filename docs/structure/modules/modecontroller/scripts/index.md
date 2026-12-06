---
uid: b1c0a003
id: modecontroller.scripts
parent: modecontroller
tags: [tooling, release]
name: {zh: "开发与发布脚本", en: "Dev & Release Scripts"}
description:
  zh: >
      scripts/ 下的工程脚本：构建单文件 exe 与 ReShade 面板、打包随包资产、状态快照、推送 GitHub、准备与上传 Release 附件、版本号规则核对、拉取官网角色表、生成拼音别名与热键词表、ini 体检等。只在开发机使用，不进 exe。
      
  en: >
      Engineering scripts under scripts/: build the single-file exe and the ReShade addon, pack bundled assets, take state snapshots, push to GitHub, prepare and upload release assets, check the version-number rule, fetch official character tables, generate pinyin aliases and hotkey hints, lint inis. Dev-machine only; not shipped in the exe.
      
revision: 05dcc77fc819c877a96bd14b3bb10d4ad7278771
updated_at: "2026-12-06T05:27:48.537Z"
fingerprint: ed3ad1e6dc8150148492facda32e9a9a304714cd6b7a2d92e2bd097c1a622ea1
source:
  - path: "scripts/build_release.py"
    line: 1
    end_line: 903
  - path: "scripts/push.py"
    line: 1
    end_line: 218
  - path: "scripts/release_version.py"
    line: 1
    end_line: 219
---
