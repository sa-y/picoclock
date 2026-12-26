---
id: display-coordinate-and-ui-layout
type: domain-rule
tags: [graphics, ui-layout, coordinate-transform, font]
status: active
source_files: [src/graphics.c, src/main.c, src/epd_ssd1680.h]
---

# 表示座標変換と画面レイアウト仕様

## 概要
縦向きネイティブ解像度（`122×250`）の e-Paper を横向き論理座標（`250×122`）として扱うための座標変換・クリッピング規則と、ステータス画面・時計画面のレイアウト座標定義。

## 論理座標 → ネイティブ座標変換
論理座標系は幅 `landscape_w = native_height`（`250`）、高さ `landscape_h = native_width`（`122`）、原点は左上。範囲外の座標（`x < 0 || x >= landscape_w || y < 0 || y >= landscape_h`）はクリッピングにより描画を無視する。

| `rotate_180` | ネイティブ X (`nx`) | ネイティブ Y (`ny`) |
| :--- | :--- | :--- |
| `false`（通常横向き） | `(native_width - 1) - y` | `x` |
| `true`（180° 回転） | `y` | `(native_height - 1) - x` |

## 文字フォールバック規則
`gfx_draw_text()` の 5×7 ASCII フォントは `0x20` (`' '`) 〜 `0x7E` (`'~'`) の 95 文字を収録している。範囲外のバイト値（`< 0x20` または `> 0x7E`）は `'?'` に置換して描画する。

## ステータス画面レイアウト (`render_status`)
起動中（`"PicoClock"` / `"Syncing NTP..."`）および初回 NTP 同期失敗時（`"NTP Sync Failed"` / `"Retrying in <N>s"`）に使用。

| 要素 | X | Y | フォント倍率 / 色 |
| :--- | ---: | ---: | :--- |
| 1 行目 (`line1`) | `10` (`UI_STATUS_X`) | `34` (`UI_STATUS_LINE1_Y`) | `scale = 2`（10×14 px）、黒 |
| 2 行目 (`line2`) | `10` (`UI_STATUS_X`) | `62` (`UI_STATUS_LINE2_Y`) | `scale = 2`（10×14 px）、黒 |

## 時計画面レイアウト (`render_clock`)
| 要素 | 位置 / サイズ | 仕様 |
| :--- | :--- | :--- |
| 日付文字列 | `(8, 6)` | `"%04d/%02d/%02d"`、`scale = 2`（10×14 px）、黒 |
| 水平区切り線 | `(8, 26)`、幅 `234` (`250 - 2 * 8`)、高さ `1` | 黒 |
| 大型時刻表示 (`HH:MM`) | `(14, 36)` | 下記 7 セグメント仕様で黒描画 |

### 7 セグメント時刻表示の寸法
| 定数 | 値 (px) | 説明 |
| :--- | ---: | :--- |
| `SEG7_DIGIT_WIDTH` | `44` | 各桁の幅 |
| `SEG7_DIGIT_HEIGHT` | `76` | 各桁の高さ |
| `SEG7_THICKNESS` | `8` | セグメントの太さ |
| `SEG7_INSET` | `2` | セグメント端の切り欠き余白 |
| `SEG7_HALF_GAP` | `1` | 中央縦ギャップの片側幅 |
| `SEG7_COLON_WIDTH` | `14` | コロン領域の幅 |
| `SEG7_COLON_DOT_SIZE` | `8` | コロン各ドットの一辺（正方形） |
| `SEG7_COLON_X_OFFSET` | `3` | コロン領域内 X オフセット |
| `SEG7_COLON_TOP_Y` | `20` | 上側ドット Y オフセット |
| `SEG7_COLON_BOT_Y` | `48` | 下側ドット Y オフセット |
| `SEG7_DIGIT_GAP` | `8` | 各桁・コロン間の水平ギャップ |

- 全幅は `44 + 8 + 44 + 8 + 14 + 8 + 44 + 8 + 44 = 222 px` となり、論理幅 `250 px` に対して左右 `14 px` の余白で中央寄せになる。
- 縦セグメント長 `v_len` は `h / 2 - SEG7_INSET - SEG7_HALF_GAP = 35 px`。

## 関連概念
- [gfx-canvas-model](../data-models/gfx-canvas-model.md)
- [graphics-rendering-api](../api-specs/graphics-rendering-api.md)
- [clock-lifecycle-and-main-loop](./clock-lifecycle-and-main-loop.md)
