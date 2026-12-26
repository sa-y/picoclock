---
id: graphics-rendering-api
type: api-spec
tags: [graphics, api, font, 7-segment]
status: active
source_files: [src/graphics.h, src/graphics.c]
---

# グラフィックス描画 API 仕様

## 概要
`gfx_canvas_t` に対して 1bpp モノクロ描画（クリア、ピクセル、矩形、水平線、5×7 ASCII テキスト、7 セグメント風の大型時刻表示）を提供するソフトウェアラスタライザ API。

## 公開関数一覧

| シグネチャ | 動作・引数制約 |
| :--- | :--- |
| `void gfx_clear(gfx_canvas_t *canvas)` | バッファ全体（`stride_bytes * native_height` バイト）を `0xFF`（全白）で塗りつぶす。キャンバスが無効な場合は何もしない |
| `void gfx_set_pixel(gfx_canvas_t *canvas, int x, int y, bool black)` | 論理横向き座標 `(x, y)` を回転変換して 1 ピクセル設定する（`black=true` でビットクリア `0`、`false` でビットセット `1`）。範囲外はクリップ |
| `void gfx_fill_rect(gfx_canvas_t *canvas, int x, int y, int w, int h, bool black)` | 左上 `(x, y)` から幅 `w` × 高さ `h` の矩形を塗りつぶす。`w <= 0` または `h <= 0` は描画なし |
| `void gfx_draw_hline(gfx_canvas_t *canvas, int x, int y, int w, bool black)` | `gfx_fill_rect(canvas, x, y, w, 1, black)` のラッパー |
| `void gfx_draw_text(gfx_canvas_t *canvas, int x, int y, const char *str, int scale, bool black)` | 5×7 ASCII フォントを `scale` 倍で横方向に描画。`!canvas_is_valid(canvas) || str == NULL || scale <= 0` 時は何もしない |
| `void gfx_draw_large_time(gfx_canvas_t *canvas, int x, int y, int hour, int min)` | `"HH:MM"` を 7 セグメント風フォントで黒（`black = true`）固定で描画する。各桁は `(hour / 10) % 10`, `hour % 10`, `(min / 10) % 10`, `min % 10` で算出（負値は `draw_large_digit` 側で無視される） |

## 組み込みフォント定義

### 5×7 ASCII ビットマップフォント (`FONT_5X7`)
- **文字範囲**: `0x20` (`' '`) 〜 `0x7E` (`'~'`)、計 `95` 文字。範囲外は `'?'` にフォールバック。
- **データ形式**: `uint8_t FONT_5X7[95][5]`、列優先（column-major）、各バイトの LSB（bit 0）が上端ピクセル。
- **文字送り幅**: `FONT_5X7_ADVANCE = 6`（グリフ幅 `5` + 間隔 `1`、`scale` 倍で適用）。

### 7 セグメントビットマスク (`SEG7_DIGITS[10]`)
ビット割り当て: `bit 0 = a (上)`, `bit 1 = b (右上)`, `bit 2 = c (右下)`, `bit 3 = d (下)`, `bit 4 = e (左下)`, `bit 5 = f (左上)`, `bit 6 = g (中央)`。

| 数字 | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| ビットマスク | `0x3F` | `0x06` | `0x5B` | `0x4F` | `0x66` | `0x6D` | `0x7D` | `0x07` | `0x7F` | `0x6F` |

## 関連概念
- [gfx-canvas-model](../data-models/gfx-canvas-model.md)
- [display-coordinate-and-ui-layout](../domain-rules/display-coordinate-and-ui-layout.md)
