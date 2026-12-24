---
id: gfx-canvas-model
type: data-model
tags: [graphics, framebuffer, e-paper]
status: active
source_files: [src/graphics.h, src/graphics.c, src/epd_ssd1680.h]
---

# 描画キャンバスとフレームバッファモデル (`gfx_canvas_t`)

## 概要
SSD1680 モノクロ e-Paper ディスプレイの物理ネイティブ寸法・バイトストライド・180° 回転設定を抽象化する描画キャンバス構造体と、1bpp フレームバッファのメモリレイアウト定義。

## `gfx_canvas_t` 構造体

| フィールド名 | 型 | SSD1680 での値 | 説明 |
| :--- | :--- | :--- | :--- |
| `buf` | `uint8_t *` | `frame_buf` | 描画先 1bpp フレームバッファへのポインタ |
| `native_width` | `int` | `EPD_NATIVE_WIDTH` (`122`) | パネル物理幅（ピクセル） |
| `native_height` | `int` | `EPD_NATIVE_HEIGHT` (`250`) | パネル物理高さ（ピクセル） |
| `stride_bytes` | `int` | `EPD_STRIDE_BYTES` (`16`) | 1 行あたりのバイト数 |
| `rotate_180` | `bool` | `cfg->epd_rotate_180` | 横向き表示を 180° 反転するかどうか |

### 有効条件 (`canvas_is_valid`)
すべての描画 API は実行前に以下を満たすことを確認し、満たさない場合は何もせずリターンする。
- `canvas != NULL`
- `canvas->buf != NULL`
- `canvas->native_width > 0`
- `canvas->native_height > 0`
- `canvas->stride_bytes > 0`

## フレームバッファ仕様（Waveshare Pico-ePaper-2.13 V4 / SSD1680）

| 定数 / 項目 | 式 / 値 | 説明 |
| :--- | :--- | :--- |
| `EPD_NATIVE_WIDTH` | `122` | ネイティブ横ピクセル数（縦向き） |
| `EPD_NATIVE_HEIGHT` | `250` | ネイティブ縦ピクセル数（縦向き） |
| `EPD_STRIDE_BYTES` | `(EPD_NATIVE_WIDTH + 7) / 8` = `16` | 1 行あたり 16 バイト（128 bit、末尾 6 bit は未使用パディング） |
| `EPD_BUFFER_SIZE` | `EPD_STRIDE_BYTES * EPD_NATIVE_HEIGHT` = `4000` | フレームバッファ総バイト数 |
| `EPD_LANDSCAPE_WIDTH` | `EPD_NATIVE_HEIGHT` = `250` | アプリ論理横幅 |
| `EPD_LANDSCAPE_HEIGHT` | `EPD_NATIVE_WIDTH` = `122` | アプリ論理高さ |

## ピクセル符号化
- **色表現**: 1 bit/pixel。`1` = 白、`0` = 黒。
- **初期クリア値**: `gfx_clear()` は `stride_bytes * native_height` バイトを `0xFF`（全白）で埋める。
- **バイト・ビット位置**: ネイティブ座標 `(nx, ny)` に対し、バイトインデックスとビットマスクは次の通り（1 バイト内 MSB ファースト）。
  - `idx = ny * stride_bytes + (nx >> 3)`
  - `mask = 0x80 >> (nx & 7)`
  - 黒描画: `buf[idx] &= ~mask`
  - 白描画: `buf[idx] |= mask`

## 関連概念
- [display-coordinate-and-ui-layout](../domain-rules/display-coordinate-and-ui-layout.md)
- [graphics-rendering-api](../api-specs/graphics-rendering-api.md)
- [epd-ssd1680-driver-api](../api-specs/epd-ssd1680-driver-api.md)
