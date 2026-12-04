---
name: emc-diagnostics-triage
description: 用户拿 EndfieldModController 的诊断包/日志报故障时用：先读哪几个文件、怎么分第三方噪音、崩溃怎么按 dump 分布定位、受控实验怎么做。仅在处理 D:\zmdmod\modecontroller（《明日方舟：终末地》Mod 管理器）时使用。
---

# EndfieldModController 故障分诊

对象：`D:\zmdmod\modecontroller`。现场通常是 `diagnostics-*.zip` + 一句现象。**先证据后代码**——错误归因会让用户白折腾。

## 1. 按顺序读这几个文件

| 文件 | 看什么 |
| --- | --- |
| `summary.txt` | 时间 / 版本 / 环境三要素、退出码释义 |
| `logs/launch.log` | 我们这条链：注入自检 → 拉起 XXMI → 进程监视 |
| `player/Player.log` | 游戏自己写的；崩溃前最后一行最有价值 |
| `reshade-*.log` / `ReShade.ini` | DLSS5 / 第一人称那侧（addon 加载、shader 报错） |
| `injection-trace.jsonl` | 五个时机（启动前/XXMI 后/游戏起来后/退出/崩溃）的注入库与进程模块快照 |

## 2. 组件自己的日志优先（比静态分析快）

| 组件 | 日志 |
| --- | --- |
| 乳摇 | `<游戏目录>\plugin\sbm_log.txt`（`[PLUGIN] READY` / `FAIL: initial config invalid`） |
| Poser | `<游戏目录>\plugin\poser_log.txt` |
| DLSS5-Feeder | `<数据根>\runtime\dlss5\dlss5-feed.log` |
| ReShade | `<数据根>\runtime\dlss5\ReShade.log`（`Failed to compile` / 贴图 not found） |

## 3. 崩溃：先做分布，再谈因果

- dump 在 `<游戏目录>\CrashSightLog\` 或 `%LOCALAPPDATA%` 下。
- **统计全部 dump 的"崩在哪个模块"分布**再下结论。反例：曾按"插件 READY 后 14 秒崩"定罪，统计 117 个 dump 后 `sbm.dll` 命中 0（真凶 `nvgpucomp64.dll` 47、`ReShade64.dll` 7）。
- 报告里 `SymInit` 的 `size:` 是内存映像大小，不是文件大小；判文件身份要用文件系统大小 / 哈希。

## 4. 受控实验（最容易破的一条）

1. 让用户测之前先冻结并告知指纹（关键 dll 大小/哈希、注入库、proxy 归属、开关值）。
2. **一次只改一个变量**。
3. 改完自问：这次改动会不会被别的路径撤销？（启动自检会按配置重放开关）
4. 用户报"能进/不能进"时当场记指纹；他给的"某组合是好的"比自己推测值钱。

## 5. 常见现象 → 先查哪

| 现象 | 先查 |
| --- | --- |
| 开了没效果 | 配置里那个开关的**真实值** + 自检结果 |
| 文件在却报错 | 按内容校验（sha256 / 大小 / 清单）；"存在≠正确"是头号返工点 |
| 起不来 / 加载中闪退 | `Player.log` 尾部 + `d3dcompiler_47.dll` / `vulkan-1.dll` 是否被 proxy 顶替（原版 4,524,496 / 831,488） |
| shader 编译失败 / 贴图丢 | `runtime\dlss5\reshade-shaders\` 逐文件核对（目录在 ≠ 文件齐） |
| 按键没反应 | `hotkey_takeover` 真值、面板是否在 `runtime\dlss5\`（关统一管理器会顺带关锁键） |
| 时好时坏 | 有没有两个同名 addon（`already registered!` ⇒ 都不工作） |

## 6. 判定归属

ReShade 自身告警、上游 addon 版本提示、反作弊常规日志 —— 无用户可见后果的**不改代码**。
定性顺序：① 有无可见后果？② 来源是我们还是上游？③ 上游问题去上游提 issue（`AGENTS.md` 第三节）。

## 7. 复现别改真机

优先在 `D:\zmdmod\modtest` 副本做；必须在真实环境试时，先备份、只动确定目标、留一键还原路径。
