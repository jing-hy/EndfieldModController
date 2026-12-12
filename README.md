<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<div align="center">

<h1>EndfieldModController</h1>

<p><i>✨ 终末地的一站式 Mod 管理器 ✨</i></p>

<p>想换装、想加物理效果、想摆姿势拍图 —— 装上它，环境不用自己配，Mod 不用手动装。</p>

<p>
  <a href="https://www.python.org/"><img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://learn.microsoft.com/windows/"><img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/jing-hy/EndfieldModController/releases"><img alt="最新版本" src="https://img.shields.io/github/v/release/jing-hy/EndfieldModController?label=Release&amp;color=f0b429&amp;logo=github"></a>
  <a href="LICENSE"><img alt="AGPL-3.0-only 许可" src="https://img.shields.io/github/license/jing-hy/EndfieldModController?label=License&amp;color=3DA639"></a>
</p>

<p>单文件 exe · Windows 10 / 11 · 当前版本 <b>1.7.5</b> —— <a href="https://github.com/jing-hy/EndfieldModController/releases">下载最新版</a></p>

<p>🌐 中文 | <a href="README.en.md">English</a></p>

<p>📖 <a href="docs/README.detailed.md">详细文档</a>　·　❓ <a href="docs/FAQ.md">常见问题</a>　·　🆕 <a href="RELEASE_NOTES.md">更新说明</a>　·　🛠 <a href="CONTRIBUTING.md">维护者指南</a></p>

</div>

---

## ✨ 能玩什么

- 👗 **换装**：Mod 压缩包拖进窗口就行，角色自动识别（中文名、社区昵称、英文代号、拼音都认）；同角色自动互斥，不会两个 Mod 抢同一批资源把游戏搞崩。
- 🌊 **物理效果**：给角色加上乳摇，开关一拨就生效，随时关掉。
- 🕺 **摆姿 / MMD**：装好 Endfield Poser 之后进游戏按 `L` 就能摆姿势、放动作，也能配合拍图。
- 🛒 **逛街挑 Mod**：内置香蕉网，看到喜欢的点一下就开始下，下完自动进库、自动归类，不用手动解压。
- 🎛 **游戏里随手切**：不用记每个 Mod 各自的快捷键，按 `Ctrl+Alt+F9` 呼出面板，点哪套就是哪套。
- 🧹 **崩了也不慌**：崩了能分清是不是 Mod 冲突，还会顺手打一份崩溃包；游戏目录被塞过别的东西，也能一键恢复干净。
- 🚀 **不用配环境**：第一次用点一下「一键启动」，缺什么自动装好，之后直接进游戏。

## 🚀 开始使用

1. 到 [Releases](https://github.com/jing-hy/EndfieldModController/releases) 下载 exe，放进**有写权限的普通目录**（别放 `Program Files`，也别放临时目录）。
2. 双击运行（会请求管理员权限），点「一键启动」。
3. 提示「请再点一次」时照做即可 —— 进游戏就有换装和摆姿了。

## 🧩 两个版本

两版能换装、调物理、摆姿、逛商城、用游戏内面板。完整版另外带 ReShade 画质链和 DLSS5 神经渲染（第一人称也能走这条路；轻量版用摆姿页达到同样效果）。

- 只换装 / 摆姿 / 逛商城 → **轻量版** `EndfieldModController-Lite.exe`，不含 ReShade，不下载也不注入；
- 还要 ReShade 画质链或 DLSS5、显卡够（RTX 20 系以上）、接受风险 → **完整版** `EndfieldModController.exe`。

> DLSS5 与 ReShade 已不再单独适配与维护，不保证新版本仍能生效。

## 💬 反馈

设置 → 维护 →「导出诊断包」，到 [Issues](https://github.com/jing-hy/EndfieldModController/issues) 发帖或加 QQ 群 **1045239747**（验证答案 `jing_hy`），附上现象即可。

## 许可与免责

本程序只做分发与编排，不修改任何组件源码（清单见[详细文档](docs/README.detailed.md)），自身为 **AGPL-3.0-only**。不是官方工具，与鹰角网络 / Hypergryph 无关；用 Mod 的协议风险由使用者自负；对游戏目录的改动一律先备份、可一键还原。
