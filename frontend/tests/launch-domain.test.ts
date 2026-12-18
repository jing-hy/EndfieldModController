// SPDX-License-Identifier: AGPL-3.0-only
// 启动页**判断**（domain/launch.ts）的边界用例：开关锁、按钮布局、状态行优先级、
// 日志行着色与追加、预警取值与结论。这里不挂组件、不碰桥接 —— 纯函数说了算。
import { describe, expect, it } from "vitest";
import {
  LAUNCH_SWITCHES,
  alertChoiceAction,
  alertHoldSeconds,
  appendLogLine,
  isLiteEdition,
  isSwitchLocked,
  launchLayout,
  launchOutcome,
  launchStatus,
  logLineTone,
  logStatus,
  hasLaunchFailure,
  normalizeLogText,
  renderApiNotice,
  selectedEffModsMissingSwitch,
  visibleSwitches,
} from "../src/domain/launch";

const master = LAUNCH_SWITCHES[0];
const dlss5 = LAUNCH_SWITCHES[1];

describe("注入开关：顺序、轻量版、总闸锁", () => {
  it("顺序冻结：总闸排第一，两个 ReShade 插件紧跟其后", () => {
    expect(master.key).toBe("reshade_disabled");
    expect(dlss5.key).toBe("dlss5_addon_enabled");
    expect(LAUNCH_SWITCHES.map((item) => item.key)).toEqual([
      "reshade_disabled",
      "dlss5_addon_enabled",
      "firstperson_addon_enabled",
      "panel_enabled",
      "hotkey_takeover",
      "efmi_injection",
      "eff_injection",
      "secondary_motion_injection",
      "poser_injection",
    ]);
  });

  it("轻量版只去掉 ReShade 那一组（恰好 3 个），面板与锁键两版都在", () => {
    expect(isLiteEdition("lite")).toBe(true);
    expect(isLiteEdition(undefined)).toBe(false);
    const lite = visibleSwitches("lite").map((item) => item.key);
    expect(lite).toHaveLength(LAUNCH_SWITCHES.length - 3);
    expect(lite).toContain("panel_enabled");
    expect(lite).toContain("hotkey_takeover");
    expect(lite).not.toContain("reshade_disabled");
  });

  it("总闸开着 ⇒ 只锁依赖 ReShade 的两个开关，其余不受影响", () => {
    const config = { reshade_disabled: true };
    expect(isSwitchLocked(config, dlss5)).toBe(true);
    expect(isSwitchLocked(config, LAUNCH_SWITCHES[2])).toBe(true);
    expect(isSwitchLocked(config, master)).toBe(false);
    expect(isSwitchLocked({ reshade_disabled: false }, dlss5)).toBe(false);
  });
});

describe("本屏状态行：优先级即用户最关心的事", () => {
  const base = { ready: true, running: false, hotReloading: false, gameLive: false, lastFailed: false };

  it("启动中压过热重载/失败/游戏在跑", () => {
    const status = launchStatus({ ...base, running: true, hotReloading: true, lastFailed: true, gameLive: true });
    expect(status.tone).toBe("busy");
    expect(status.badge).toBe("启动中");
  });

  it("上次启动失败要报警（而不是装作没事）", () => {
    expect(launchStatus({ ...base, lastFailed: true }).tone).toBe("error");
  });

  it("状态还没读到 = 等待状态，但仍然是可点的（不能挡启动）", () => {
    expect(launchStatus({ ...base, ready: false }).badge).toBe("等待状态");
    expect(launchStatus(base).badge).toBe("就绪");
  });
});

describe("主操作布局 / 渲染 API", () => {
  it("游戏在跑才切成两个按钮", () => {
    expect(launchLayout(true)).toBe("split");
    expect(launchLayout(false)).toBe("single");
  });

  it("Vulkan / D3D12 必须用警告语气点出「服装 Mod 不生效」", () => {
    expect(renderApiNotice("vulkan")).toMatchObject({ tone: "warn" });
    expect(renderApiNotice("D3D12")).toMatchObject({ tone: "warn" });
    expect(renderApiNotice("d3d11")).toMatchObject({ tone: "muted" });
    expect(renderApiNotice("")).toBeNull();
  });
});

describe("日志：规整、追加、着色", () => {
  it("后端整段文本 ⇒ 去空行、统一换行", () => {
    expect(normalizeLogText("a\r\n\r\nb\n")).toBe("a\nb");
    expect(normalizeLogText(null)).toBe("");
  });

  it("追加一行时不留重复空行", () => {
    expect(appendLogLine("", "x")).toBe("x");
    expect(appendLogLine("a\n\n", "b")).toBe("a\nb");
  });

  it("行着色：错误 > 警告 > 成功 > 进行中 > 常规", () => {
    expect(logLineTone("[launch] 启动失败：bridge not ready")).toBe("error");
    expect(logLineTone("警告：缺 dlss5-feed.addon64")).toBe("warn");
    expect(logLineTone("已就位 plugin\\sbm.dll")).toBe("ok");
    expect(logLineTone("正在重建 Mod 目录…")).toBe("busy");
    expect(logLineTone("XXMI Launcher started")).toBe("normal");
  });

  it("只看日志末尾：历史里的失败不冒充「这次失败」", () => {
    expect(hasLaunchFailure("启动失败：bridge not ready")).toBe(true);
    const stale = [
      "启动失败：上一次的故障",
      "已重新拉起",
      "注入自检通过",
      "正在重建 Mod 目录…",
      "正在拉起 XXMI Launcher…",
      "进程监视中",
    ].join("\n");
    expect(hasLaunchFailure(stale)).toBe(false);
    expect(hasLaunchFailure("")).toBe(false);
  });

  it("日志卡头状态：启动中优先，其次跟随中，再有内容=已停止，空=未开始", () => {
    expect(logStatus({ polling: true, running: true, hasText: false }).key).toBe("实时跟随中");
    expect(logStatus({ polling: true, running: false, hasText: true }).key).toBe("日志实时跟随中");
    expect(logStatus({ polling: false, running: false, hasText: true }).tone).toBe("muted");
    expect(logStatus({ polling: false, running: false, hasText: false }).key).toBe("未开始");
  });
});

describe("启动前预警：停留秒数与三选一的落点", () => {
  it("停留秒数取「单条 > 整份 > 默认 10」，负数按 0", () => {
    expect(alertHoldSeconds({ hold_seconds: 3 }, { hold_seconds: 20 })).toBe(3);
    expect(alertHoldSeconds({}, { hold_seconds: 20 })).toBe(20);
    expect(alertHoldSeconds({}, {})).toBe(10);
    expect(alertHoldSeconds({ hold_seconds: -5 }, {})).toBe(0);
  });

  it("主按钮=true ⇒ 还原配置；额外按钮 launch ⇒ 仍然启动；取消 ⇒ 保持", () => {
    expect(alertChoiceAction(true)).toBe("restore");
    expect(alertChoiceAction("launch")).toBe("launch");
    expect(alertChoiceAction(false)).toBe("hold");
    expect(alertChoiceAction(null)).toBe("hold");
  });
});

describe("启动收尾：什么时候打扰用户", () => {
  it("起来了且不是第一次 ⇒ 静默成功（不弹窗）", () => {
    expect(launchOutcome({ gameOk: true, needSecondStart: false }).promptAgain).toBe(false);
  });

  it("起来了但是第一次 / 没起来 ⇒ 都要给「再次启动」", () => {
    expect(launchOutcome({ gameOk: true, needSecondStart: true }).title).toBe("第一次启动：再点一次");
    const failed = launchOutcome({ gameOk: false, needSecondStart: false, reason: "10 秒内退出" });
    expect(failed.promptAgain).toBe(true);
    expect(failed.lines[0]).toBe("10 秒内退出");
  });

  it("关闭 EFF 时挑出已勾选的 EFF Mod；开启后返回空", () => {
    const mods = [
      { id: "m1", name: "小刻 EFF", requires_eff: true },
      { id: "m2", name: "普通服装", requires_eff: false },
      { id: "m3", name: "提弗洛斯 EFF", requires_eff: true },
    ];
    expect(selectedEffModsMissingSwitch(mods, ["m1", "m2"], false)).toEqual([
      { id: "m1", name: "小刻 EFF" },
    ]);
    expect(selectedEffModsMissingSwitch(mods, ["m1", "m2"], true)).toEqual([]);
  });
});
