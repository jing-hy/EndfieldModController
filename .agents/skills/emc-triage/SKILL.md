---
name: emc-triage
description: 用户拿 EndfieldModController 的诊断包/日志报故障时用：按顺序读哪几个文件、哪些是第三方噪音、崩溃怎么按 dump 分布定位、受控实验怎么做。先证据后代码。仅在处理 D:\zmdmod\modecontroller 时使用。
---

# EMC 故障分诊

## 1. 读文件顺序

| 顺序 | 文件 | 看什么 |
| --- | --- | --- |
| 1 | `summary.txt` | 时间 / 版本 / 环境、退出码 |
| 2 | `logs/launch.log` | 我们的链：注入自检 → 拉起 XXMI → 进程监视 |
| 3 | `player/Player.log` | 游戏自己写的，崩溃前最后一行最值钱 |
| 4 | `injection-trace.jsonl` | 五时机的注入库与进程模块快照 |
| 5 | `reshade-*` | addon 加载与 shader 编译 |

## 2. 组件日志优先（比静态分析快）

乳摇 `plugin\sbm_log.txt`；Poser `plugin\poser_log.txt`；DLSS5 `runtime\dlss5\dlss5-feed.log`；ReShade `runtime\dlss5\ReShade.log`。

## 3. 崩溃：先统计分布，再谈因果

- 先把**全部 dump 崩在哪个模块**统计出来（曾按"插件 READY 后 14 秒崩"定罪，统计 117 个 dump 后 `sbm.dll` 命中 0，真凶是显卡编译模块）。
- `SymInit` 的 `size:` 是内存映像大小，不是文件大小；判文件身份用文件大小 / 哈希。
- 用户说"我这次自己退出的" ⇒ 先排除误报（CrashSight 的 `reportException` 只是被捕获的异常，不等于崩溃）。

## 4. 受控实验（最容易破的一条）

1. 测之前冻结环境并告知指纹（关键 dll 大小/哈希、注入库、proxy 归属、开关真值）。
2. 一次只改一个变量。
3. 自问：这次改动会不会被启动自检按配置重放掉？
4. 用户给的"某组合是好的"比任何推断值钱。

## 5. 现象 → 先查

| 现象 | 先查 |
| --- | --- |
| 开了没效果 | 配置里那个开关的真实值 + 自检结果 |
| 文件在却报错 | 按内容校验（sha256 / 大小 / 清单）——存在 ≠ 正确 |
| 起不来 / 加载中闪退 | `Player.log` 尾部 + `d3dcompiler_47.dll` / `vulkan-1.dll` 是否被 proxy 顶替 |
| 按键没反应 | `hotkey_takeover` 真值 + 面板是否在 `runtime\dlss5\` |
| 时好时坏 | 是否两个同名 addon（`already registered` ⇒ 都不工作） |

## 6. 归属与复现

无用户可见后果的 ReShade / 上游告警**不改代码**；上游问题去上游提。复现优先在 `D:\zmdmod\modtest`，必须在真机试时先备份并留还原路径。

## 验收

结论落到"哪个文件哪一行 / 哪个开关真值 / 哪个模块命中"，并给验证路径；没有证据就写"缺什么"，不硬给结论。
