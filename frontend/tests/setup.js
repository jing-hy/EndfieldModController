// SPDX-License-Identifier: AGPL-3.0-only
// jsdom 缺的东西集中补：pywebview 桥、matchMedia、ResizeObserver。
// 每个用例前重置，避免用例之间互相串（本地存储 / 桥调用都要干净）。
import { beforeEach } from "vitest";

beforeEach(() => {
  try { localStorage.clear(); } catch (e) { /* 隐私模式 */ }
  window.pywebview = { api: {} };
  if (!window.matchMedia) {
    window.matchMedia = () => ({
      matches: false, addEventListener() {}, removeEventListener() {},
      addListener() {}, removeListener() {},
    });
  }
  if (!window.ResizeObserver) {
    window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  }
});
