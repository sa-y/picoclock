---
id: epd-ssd1680-driver-api
type: api-spec
tags: [e-paper, ssd1680, spi, driver, api]
status: active
source_files: [src/epd_ssd1680.h, src/epd_ssd1680.c, src/app_config.h]
---

# SSD1680 e-Paper ドライバ API 仕様

## 概要
Waveshare Pico-ePaper-2.13（V4 / SSD1680）を SPI1 経由で制御し、全画面初期化・全画面更新・部分更新・ディープスリープを提供するハードウェアドライバ API。

## ハードウェアピン配置と通信設定
すべてのマクロは `-D` コンパイルフラグで上書き可能。

| マクロ | デフォルト値 | 役割 |
| :--- | :--- | :--- |
| `EPD_SPI_PORT` | `spi1` | 使用 SPI ペリフェラル |
| `EPD_PIN_DC` | `8` (`GP8`) | Data / Command 切替（出力、初期 `0`） |
| `EPD_PIN_CS` | `9` (`GP9`) | Chip Select（出力、初期 `1`） |
| `EPD_PIN_SCK` | `10` (`GP10`) | SPI1 クロック |
| `EPD_PIN_MOSI` | `11` (`GP11`) | SPI1 データ出力（DIN） |
| `EPD_PIN_RST` | `12` (`GP12`) | ハードウェアリセット（出力、初期 `1`） |
| `EPD_PIN_BUSY` | `13` (`GP13`) | BUSY 入力（Low で完了、`GPIO_IRQ_LEVEL_LOW` 使用） |
| `EPD_SPI_BAUDRATE` | `4000000` (4 MHz) | SPI ボーレート |
| `EPD_BUSY_TIMEOUT_MS` | `10000` (10 秒) | BUSY 待機時の安全タイムアウト |

## 公開関数一覧

| シグネチャ | 説明・戻り値 |
| :--- | :--- |
| `bool epd_init_full(void)` | GPIO/SPI を初期化（冪等）し、ハードウェアリセット＋ソフトウェアリセット＋パネル初期設定を行う。タイムアウト時は `false` |
| `bool epd_display_full(const uint8_t *image)` | `4000` バイトのフレームバッファを BW RAM (`0x24`) と RED RAM (`0x26`) の両方に書き込み、全画面更新（`0xF7`）を実行する。`image == NULL` またはタイムアウト時は `false` |
| `bool epd_display_partial(const uint8_t *image)` | 短いリセットパルスでスリープ復帰し、部分更新用ボーダー（`0x80`）の設定、BW RAM (`0x24`) への書き込み、および部分更新（`0xFF`）を実行する。`image == NULL` またはタイムアウト時は `false` |
| `void epd_sleep(void)` | SSD1680 を Deep Sleep Mode 1（`0x10`, `0x01`）へ移行し、`power_sleep_ms(100)` で 100 ms 待機する。未初期化（`!s_hw_initialized`）時は即リターン |

> 内部関数 `epd_hw_init()` は初回のみ GPIO / SPI / IRQ を初期化するが、2 回目以降の呼び出しでも毎回 `spi_set_baudrate(EPD_SPI_PORT, EPD_SPI_BAUDRATE)` を再実行し、システムクロック変更後の SPI 通信速度を保証する。

## 使用する SSD1680 コマンドとパラメータ

| コマンド | コード | 主なパラメータ / 用途 |
| :--- | :--- | :--- |
| Driver Output Control | `0x01` | `max_gate = 249`（下位/上位バイト）、`0x00`（通常スキャン） |
| Deep Sleep Mode | `0x10` | `0x01`（Deep Sleep Mode 1） |
| Data Entry Mode | `0x11` | `0x03`（X インクリメント、Y インクリメント） |
| Software Reset | `0x12` | なし（`epd_init_full` のみ使用） |
| Temperature Sensor Control | `0x18` | `0x80`（内蔵温度センサー） |
| Master Activation | `0x20` | なし（更新トリガ） |
| Display Update Control 1 | `0x21` | `0x00`, `0x80`（通常 + Source Mode） |
| Display Update Control 2 | `0x22` | `0xF7`（全画面更新）/ `0xFF`（部分更新） |
| Write RAM (BW) | `0x24` | `4000` バイト（`1`=白、`0`=黒） |
| Write RAM (RED / Previous) | `0x26` | `4000` バイト（全画面更新時に基準画像として同期） |
| Border Waveform Control | `0x3C` | `0x05`（全画面）/ `0x80`（部分更新） |
| Set RAM X Address Range | `0x44` | `0`, `EPD_STRIDE_BYTES - 1` (`15`) |
| Set RAM Y Address Range | `0x45` | `0`, `max_gate` (`249`)（各 2 バイト LE） |
| Set RAM X Counter | `0x4E` | `0` |
| Set RAM Y Counter | `0x4F` | `0`（2 バイト LE） |

## タイミング定数
- ハードウェアリセット（`epd_reset`）: High `20 ms` → Low `2 ms` → High `20 ms`
- 部分更新ウェイクアップ: Low `2 ms` → High `2 ms`
- ディープスリープ安定待ち: `100 ms`（`power_sleep_ms` 使用）

## 関連概念
- [gfx-canvas-model](../data-models/gfx-canvas-model.md)
- [epd-refresh-policy](../domain-rules/epd-refresh-policy.md)
- [epd-busy-irq-sleep-waiting](../architecture-decisions/epd-busy-irq-sleep-waiting.md)
