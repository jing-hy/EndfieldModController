// SPDX-License-Identifier: AGPL-3.0-only
// 「中转 Mod 目录」这一栏显示什么（2026-12-13 现场：Mod 铺一处、游戏读另一处）。
//
// 契约：开内置时这一栏是置灰的（由程序决定），显示值必须跟着**生效的那份 EFMI**，
// 而不是配置里那个可能还是外部旧值的字段；外部模式下照旧显示用户自己填的值。
import { describe, expect, it } from "vitest";

import { stagingDisplayValue, usesBuiltinRuntime } from "../src/domain/settings";

/** 没开「锁定所有路径」的状态（新参数：锁着时一律显示程序算的那个位置）。 */
const UNLOCKED = { paths_locked: false, path_defaults: {} };

describe("stagingDisplayValue", () => {
  it("开内置时显示后端的派生值，而不是灰着的旧值", () => {
    const settings = {
      use_builtin_runtime: true,
      staging_auto: "D:\\app\\runtime\\builtin\\XXMI\\EFMI\\Mods",
    };
    expect(usesBuiltinRuntime(settings)).toBe(true);
    expect(stagingDisplayValue(UNLOCKED, settings, "D:\\EFMI\\Mods")).toBe(
      "D:\\app\\runtime\\builtin\\XXMI\\EFMI\\Mods",
    );
  });

  it("外部模式下照旧显示用户自己填的路径", () => {
    const settings = {
      use_builtin_runtime: false,
      staging_auto: "D:\\app\\runtime\\builtin\\XXMI\\EFMI\\Mods",
    };
    expect(stagingDisplayValue(UNLOCKED, settings, "D:\\EFMI\\Mods")).toBe("D:\\EFMI\\Mods");
  });

  it("锁路径时显示程序算的默认值（灰着也要是游戏真正读的那个位置）", () => {
    const state = {
      paths_locked: true,
      path_defaults: { staging_mods_dir: "runtime/builtin/XXMI/EFMI/Mods" },
    };
    const settings = { use_builtin_runtime: false, staging_mods_dir: "D:\\EFMI\\Mods" };
    expect(stagingDisplayValue(state, settings, "D:\\EFMI\\Mods")).toBe(
      "runtime/builtin/XXMI/EFMI/Mods",
    );
  });

  it("后端没给派生值时退回字段值（不显示空白）", () => {
    expect(stagingDisplayValue(UNLOCKED, { use_builtin_runtime: true }, "D:\\EFMI\\Mods")).toBe(
      "D:\\EFMI\\Mods",
    );
  });
});