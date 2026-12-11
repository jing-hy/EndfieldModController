// SPDX-License-Identifier: AGPL-3.0-only
// 「⋯ 更多」这类就地浮层的**几何判断**（纯函数，服装页与辅助页共用）。
//
// 历史教训（2026-10-05）：两个页面各自写死一个"估计高度"，菜单项一多就往窗口外面跑，
// 最后几项点不到。现在的口径是：
//   ① 尺寸实测（由调用方把 offsetWidth/offsetHeight 传进来），不猜；
//   ② 下方放不下就翻到按钮上方，四周再统一夹进视口（至少留 8px）；
//   ③ 逻辑只有这一份。

/** 菜单与按钮之间的缝隙。 */
export const MENU_GAP = 4;
/** 菜单与视口边缘的最小留白。 */
export const MENU_MARGIN = 8;

/** 触发按钮的矩形（与 DOMRect 兼容，只要这四个数）。 */
export interface AnchorBox {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** 菜单实测尺寸（拿不到高度时传 0：只做横向夹取）。 */
export interface MenuSize {
  width?: number;
  height?: number;
}

/** 视口尺寸（window.innerWidth / innerHeight）。 */
export interface ViewportSize {
  width?: number;
  height?: number;
}

/** 算好的菜单位置（已取整）。 */
export interface MenuPosition {
  x: number;
  y: number;
}

/**
 * 给按钮矩形 + 菜单尺寸 + 视口尺寸，返回夹取后的位置。
 *
 * 横向：默认右对齐到按钮，再夹进视口；
 * 纵向：默认往下弹；下方不够就翻到按钮上方；都放不下才贴着下沿（配合 max-height 滚动）。
 */
export function placeMenu(
  box: AnchorBox,
  size: MenuSize,
  viewport: ViewportSize,
): MenuPosition {
  const vw = Number(viewport.width) || 1200;
  const vh = Number(viewport.height) || 800;
  const w = Number(size.width) || 176;
  const h = Math.max(0, Number(size.height) || 0);
  const limitY = Math.max(MENU_MARGIN, vh - h - MENU_MARGIN);

  let x = box.right - w;
  x = Math.min(x, vw - w - MENU_MARGIN);
  x = Math.max(MENU_MARGIN, x);

  let y = box.bottom + MENU_GAP;
  if (h && y > limitY) {
    const above = box.top - h - MENU_GAP;
    y = above >= MENU_MARGIN ? above : limitY;
  }
  y = Math.max(MENU_MARGIN, Math.min(y, limitY));

  return { x: Math.round(x), y: Math.round(y) };
}
