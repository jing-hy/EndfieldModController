// SPDX-License-Identifier: AGPL-3.0-only
import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig({
  plugins: [vue(), viteSingleFile()],
  base: "./",
  // 演示构建开关：VITE_UI_DEMO=1 时把 __UI_DEMO__ 编译成 true（模拟桥可用），
  // 正式构建是 false —— 常量折叠后 rollup 会把 mock / 夹具整块摇掉（有守护测试核对产物）。
  define: {
    __UI_DEMO__: JSON.stringify(process.env.VITE_UI_DEMO === "1"),
  },
  build: {
    outDir: "../web/dist",
    emptyOutDir: true,
    target: "es2019",
    cssCodeSplit: false,
    assetsInlineLimit: 100000000,
    rollupOptions: {
      output: {
        format: "iife",
        inlineDynamicImports: true,
      },
    },
  },
});
