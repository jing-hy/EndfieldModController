<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<div align="center">

<h1>EndfieldModController</h1>

<p>《明日方舟：终末地》的一站式 Mod 管理器 —— 服装 Mod、物理效果、摆姿 / MMD 播放、商城下载，
一次「一键启动」全部就位，运行环境从零自动装好。</p>

<p>
  <a href="https://www.python.org/"><img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://learn.microsoft.com/windows/"><img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/jing-hy/EndfieldModController/releases"><img alt="最新版本" src="https://img.shields.io/github/v/release/jing-hy/EndfieldModController?label=Release&amp;color=f0b429&amp;logo=github"></a>
  <a href="LICENSE"><img alt="AGPL-3.0-only 许可" src="https://img.shields.io/github/license/jing-hy/EndfieldModController?label=License&amp;color=3DA639"></a>
</p>

<p>Windows 桌面程序，单文件 exe。当前版本 <b>1.7.5</b> —— <a href="https://github.com/jing-hy/EndfieldModController/releases">下载最新版</a></p>

<p>🌐 中文 | <a href="README.en.md">English</a></p>

<p>📖 <a href="docs/README.detailed.md">详细文档</a>　·　❓ <a href="docs/FAQ.md">常见问题</a>　·　🆕 <a href="RELEASE_NOTES.md">更新说明</a>　·　🛠 <a href="CONTRIBUTING.md">维护者指南</a></p>

</div>

---

## 它能做什么

- **一键启动**（启动页）：补齐运行环境、跑一遍自检、拉起注入器，缺什么自动补；同页还有注入开关、诊断工具与运行日志。
- **服装 Mod**：压缩包拖进来即导入，自动识别角色、同角色互斥防崩；勾选保存，启动时生效，可切角色视图。
- **辅助 Mod**：壁纸、隐藏界面、公共前置这类不绑角色的 Mod 单独一页。
- **商城与下载**：内置香蕉网，浏览、搜索、一键下载，下完自动入库；下载进度都在「下载」页。
- **依赖**：各组件的状态与补齐。
- **游戏内面板**：进游戏按 `Ctrl+Alt+F9` 呼出，直接点选 Mod 档位。
- **崩溃与净化**：崩了能分清原因；游戏目录里的第三方注入物先备份再移走，可一键还原。

## 两个版本

两版界面与功能基本一致，都能换装、调物理、摆姿、逛商城、用游戏内面板。**完整版多出 ReShade 画质链与 DLSS5 神经渲染**，也因此多一个「第一人称视角」开关；轻量版用 Poser 摆姿页达到同样的效果。

- 只换装 / 摆姿 / 逛商城 → **轻量版** `EndfieldModController-Lite.exe`，不含 ReShade，不下载也不注入；
- 还要 ReShade 画质链或 DLSS5、显卡够、接受风险 → **完整版** `EndfieldModController.exe`。

> DLSS5 与 ReShade 已不再单独适配与维护（官方风险与设备要求都高，DLSS5 需 RTX 20 系以上），不保证新版本仍能生效。

两版共用同一份数据根（`config.json` / `runtime\` / `library\`），放同一目录即可互换。

## 开始使用

1. 从 [Releases](https://github.com/jing-hy/EndfieldModController/releases) 下载 exe，放进**有写权限的普通目录**（别放 `Program Files` 或临时目录）。
2. 双击运行（会请求管理员权限），点「一键启动」；提示「请再点一次」时照做即可。
3. 语言、路径、下载线路等，都在左下角齿轮的「设置」里。

## 许可与免责

本程序只做分发与编排，不修改任何组件源码，版权归各自作者（清单见[详细文档](docs/README.detailed.md)）。本项目自身为 **AGPL-3.0-only**，条款见 [LICENSE](LICENSE)。

本程序不是官方工具，与鹰角网络 / Hypergryph 无关；使用 Mod 可能违反游戏用户协议，风险由使用者自负。程序只读写游戏目录里的注入类文件，一律先备份、可一键还原，不会修改游戏本体、资源与存档。

## 反馈

设置 → 维护 →「导出诊断包」可打包日志与设备信息。到 [Issues](https://github.com/jing-hy/EndfieldModController/issues) 发帖或加 QQ 群 **1045239747**（验证答案 `jing_hy`），附上现象即可。
