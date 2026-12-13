// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层**接线**的行为断言：点一行发什么调用、发完之后界面怎么变、
// 灰行点不动、重载/收起发什么。真挂载 OverlayApp（桥接按模块 mock）。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const h = vi.hoisted(() => ({ calls: [], replies: {} as Record<string, unknown> }));

vi.mock("../src/overlay/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    h.calls.push([method, ...args]);
    const reply = h.replies[method];
    return typeof reply === "function" ? (reply as (...a: unknown[]) => unknown)(...args) : reply;
  }),
  ready: () => true,
  waitReady: async () => true,
}));

import OverlayApp from "../src/overlay/OverlayApp.vue";

const flush = async (rounds = 20) => {
  for (let i = 0; i < rounds; i += 1) await Promise.resolve();
};

const methodCalls = (name: string) => h.calls.filter((entry) => entry[0] === name);

/** 一组最小的面板数据：一个角色、一个 Mod、两条动作（一条可切、一条灰）。
 *  注意 groups **不带** index/current（照后端真实返回），档位由扁平 actions 补。 */
const groupsFixture = () => [
  {
    char_group: "安洁莉娜",
    mods: [
      {
        mod_name: "服装包",
        switchable: 1,
        total: 2,
        actions: [
          { wire_id: 11, label: "Outfit", hint: "服装", switchable: true, key_label: "F2", values: ["A", "B"] },
          { wire_id: 12, label: "Reset", switchable: false, unsupported_reason: "按下即复位，没有可保存的档位" },
        ],
      },
    ],
  },
];

const actionsFixture = () => [
  { wire_id: 11, label: "Outfit", hint: "服装", switchable: true, index: 0, current: "A" },
  { wire_id: 12, label: "Reset", switchable: false, unsupported_reason: "按下即复位，没有可保存的档位" },
];

let wrapper: ReturnType<typeof mount> | null = null;

const mountPanel = async (status = {}, groups = groupsFixture()) => {
  h.replies.bootstrap = {
    ok: true,
    status: {
      game_running: true, reload_busy: false, hotkey: "Ctrl+Alt+F9",
      intro_pending: false, theme: "light", theme_accent: "blue", ...status,
    },
    groups,
    actions: actionsFixture(),
  };
  wrapper = mount(OverlayApp, { attachTo: document.body });
  await flush();
  await wrapper.vm.$nextTick();
  await flush();
  return wrapper;
};

/** 进到二级（点第一张 Mod 卡）。 */
const openFirstMod = async () => {
  await wrapper!.find(".ov-card").trigger("click");
  await flush();
  await wrapper!.vm.$nextTick();
};

beforeEach(() => {
  h.calls.length = 0;
  h.replies = {};
});

afterEach(() => {
  if (wrapper) wrapper.unmount();
  wrapper = null;
  vi.useRealTimers();
});

describe("一级：Mod 卡片", () => {
  it("点一张卡进二级，返回能回到列表", async () => {
    await mountPanel();
    expect(wrapper!.findAll(".ov-card")).toHaveLength(1);
    // 卡片上写着角色名与分数
    expect(wrapper!.find(".ov-card-meta").text()).toContain("安洁莉娜");
    expect(wrapper!.find(".ov-card-meta").text()).toContain("1/2");

    await openFirstMod();
    expect(wrapper!.findAll(".ov-row")).toHaveLength(2);

    await wrapper!.find(".ov-back").trigger("click");
    await flush();
    expect(wrapper!.findAll(".ov-card")).toHaveLength(1);
    expect(wrapper!.findAll(".ov-row")).toHaveLength(0);
  });
});

describe("点一行 = 切一档", () => {
  it("点可切换的行发 apply_action(wire_id)，并把后端回报的档位显示出来", async () => {
    await mountPanel();
    await openFirstMod();

    // 档位来自扁平 actions 的合并（后端 groups 里没有 current）
    expect(wrapper!.findAll(".ov-row")[0].find(".ov-value").text()).toBe("A");

    h.replies.apply_action = { ok: true, index: 1, to: "B", reload: "queued" };
    await wrapper!.findAll(".ov-row")[0].trigger("click");
    await flush();
    await wrapper!.vm.$nextTick();

    expect(methodCalls("apply_action")).toHaveLength(1);
    expect(methodCalls("apply_action")[0][1]).toBe(11);
    // 立即反馈：本地档位已经前进
    expect(wrapper!.findAll(".ov-row")[0].find(".ov-value").text()).toBe("B");
    // 2026-12-13：提示条只看后端状态（是否按着 Alt 在排队）——没按就**不弹**，
    // 不能"点一下就闪一条请松开 Alt"。
    expect(wrapper!.find(".ov-reload-hint").exists()).toBe(false);
  });

  it("灰行点不动：不发任何调用，右侧写明原因", async () => {
    await mountPanel();
    await openFirstMod();

    const greyRow = wrapper!.findAll(".ov-row")[1];
    expect(greyRow.classes()).toContain("disabled");
    expect(greyRow.find(".ov-value").text()).toContain("按下即复位");

    await greyRow.trigger("click");
    await flush();
    expect(methodCalls("apply_action")).toHaveLength(0);
  });

  it("后端拒绝时改成一行错误提示，档位不动", async () => {
    await mountPanel();
    await openFirstMod();

    h.replies.apply_action = { ok: false, error: "点太快了，稍等一下" };
    await wrapper!.findAll(".ov-row")[0].trigger("click");
    await flush();
    await wrapper!.vm.$nextTick();

    expect(wrapper!.find(".ov-toast").classes()).toContain("danger");
    expect(wrapper!.find(".ov-toast").text()).toBe("点太快了，稍等一下");
    expect(wrapper!.findAll(".ov-row")[0].find(".ov-value").text()).toBe("A");
  });
});

describe("底部与收起", () => {
  it("游戏在跑时点重载会发 reload；没按 Alt 就不弹提示", async () => {
    await mountPanel();
    h.replies.reload = { ok: true, message: "已排队重载" };

    const button = wrapper!.find(".ov-reload");
    expect(button.attributes("disabled")).toBeUndefined();
    await button.trigger("click");
    await flush();
    await wrapper!.vm.$nextTick();

    expect(methodCalls("reload")).toHaveLength(1);
    // 提示条只在"后端确实因为按着 Alt 在等"时出现（见 overlay-panel-state 的用例）
    expect(wrapper!.find(".ov-reload-hint").exists()).toBe(false);
    // 排队之后按钮自己禁用，连点也不会再发一次
    await wrapper!.find(".ov-reload").trigger("click");
    await flush();
    expect(methodCalls("reload")).toHaveLength(1);
  });

  it("游戏没在跑时重载按钮禁用（点了也没有意义）", async () => {
    await mountPanel({ game_running: false });
    expect(wrapper!.find(".ov-reload").attributes("disabled")).toBeDefined();
    await wrapper!.find(".ov-reload").trigger("click");
    await flush();
    expect(methodCalls("reload")).toHaveLength(0);
  });

  it("点「收起」与按 Esc 都发 close", async () => {
    await mountPanel();
    await wrapper!.find(".ov-icon").trigger("click");
    await flush();
    expect(methodCalls("close")).toHaveLength(1);

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await flush();
    expect(methodCalls("close")).toHaveLength(2);
  });
});
