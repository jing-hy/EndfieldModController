// SPDX-License-Identifier: AGPL-3.0-only
// 前端静态检查：只覆盖**已迁移到 TypeScript 的目录**（旧 JS 逐步纳入，避免一次性红）。
//
// 三条项目规矩写在这里，别靠 code review 记：
//   ① 颜色只能来自令牌（代码里不许写 #hex）；
//   ② 视图与视图模型不许直接碰端口实现（只能经组合根 bridge/index）；
//   ③ 领域层是纯函数（不许 import vue，也不许 import 任何视图/端口）。
import js from "@eslint/js";
import globals from "globals";
import tseslint from "typescript-eslint";

const MIGRATED = ["src/lib/bridge/**/*.ts", "src/domain/**/*.ts", "src/viewmodels/**/*.ts", "tests/**/*.ts"];

export default tseslint.config(
  {
    ignores: [
      "node_modules/**",
      "../web/dist/**",
      "src/**/*.js",
      "src/**/*.vue",
      "src/lib/bridge/types.gen.ts",
      // 旧用例是 JS，迁移到 TS 之前不纳入（见 docs/dev/前端设计基准.md 的迁移顺序）
      "tests/**/*.js",
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: MIGRATED,
    languageOptions: { ecmaVersion: 2022, sourceType: "module", globals: { ...globals.browser } },
    rules: {
      // ① 代码里不许写死颜色值（模板与 CSS 的守护在 tests/architecture 里另有一条）
      "no-restricted-syntax": [
        "error",
        {
          selector: "Literal[value=/#[0-9a-fA-F]{3,8}\\b/]",
          message: "颜色必须来自令牌（var(--…)）：代码里不许写 #hex。",
        },
        {
          selector: "TemplateElement[value.raw=/#[0-9a-fA-F]{3,8}\\b/]",
          message: "颜色必须来自令牌（var(--…)）：代码里不许写 #hex。",
        },
      ],
      "@typescript-eslint/no-explicit-any": "warn",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    },
  },
  {
    files: ["src/domain/**/*.ts"],
    rules: {
      // ③ 领域层只做判断：不认识框架、不认识桥接、不认识视图
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["vue", "**/lib/**", "**/views/**", "**/viewmodels/**"], message: "领域层必须是纯函数：不许依赖框架、端口与视图。" },
          ],
        },
      ],
    },
  },
  {
    files: ["src/views/**/*.ts", "src/viewmodels/**/*.ts"],
    rules: {
      // ② 视图与视图模型只经组合根拿端口，不许直接 import 实现
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["**/lib/bridge/pywebview", "**/lib/bridge/mock", "**/lib/bridge/pywebview.ts", "**/lib/bridge/mock.ts"], message: "端口实现只能由组合根 lib/bridge/index.ts 选择。" },
          ],
        },
      ],
    },
  },
);
