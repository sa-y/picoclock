---
id: rp2040-clock-and-deep-sleep-strategy
type: architecture-decision
tags: [power-management, rp2040, clock, architecture]
status: active
source_files: [src/power_mgmt.c, src/power_mgmt.h, src/epd_ssd1680.c, src/main.c]
---

# RP2040 動的クロック制御とディープスリープ戦略

## 概要
バッテリー・USB 給電いずれでも消費電力を最小化するため、通常動作を 12 MHz XOSC（PLL 全停止）に落とし、必要な瞬間のみ 125 MHz PLL_SYS を起動するとともに、待機時は `SLEEPDEEP` + クロックゲーティングで不要クロックを遮断する設計判断。

## 設計内容

### 1. RTC クロック源の XOSC への切り替え
RP2040 のデフォルトでは `clk_rtc` が `PLL_USB` 由来のため、そのまま `pll_usb` を停止すると RTC が止まる。`power_init()` で `clk_rtc` を `XOSC / 256`（`12 MHz / 256 = 46,875 Hz`）へ切り替えることで、RTC の動作を維持したまま `clk_usb` および `pll_usb` を安全に停止できるようにする（`clk_adc` も常時停止）。

### 2. 12 MHz / 125 MHz の動的切替
- 通常時（描画・待機）はグリッチレスマルチプレクサ経由で `clk_sys` / `clk_peri` を 12 MHz XOSC に落とし、`pll_sys` を停止する。
- Wi-Fi / NTP 同期時のみ `power_set_clock_normal()` で `pll_sys` を再初期化して 125 MHz（`SYS_CLK_HZ`）へ復帰し、終了直後に 12 MHz へ戻す。
- `power_set_clock_normal()` でも `pll_init()` の前に必ず `clk_sys` を `clk_ref` へ退避し、PLL 再設定中の不正クロック供給を防ぐ。

### 3. ペリフェラルボーレート追従
`clk_peri` が 12 MHz ↔ 125 MHz で変動するため、`clk_peri` に依存する以下のペリフェラルは追従して再設定を行う。
- **SPI1（SSD1680）**: `epd_hw_init()` が呼び出しのたびに `spi_set_baudrate(EPD_SPI_PORT, EPD_SPI_BAUDRATE)`（4 MHz）を再実行する。
- **UART stdio**: `LIB_PICO_STDIO_UART` 有効時、クロック切替・スリープ前に `uart_default_tx_wait_blocking()` で送信完了を待ち、切替後に `uart_set_baudrate(uart_default, PICO_DEFAULT_UART_BAUD_RATE)` を再設定する。

### 4. USB stdio 有効時の自動縮退
`LIB_PICO_STDIO_USB` 有効時は USB CDC 接続を維持する必要があるため、`pll_usb` / `clk_usb` の停止を行わず、`sleep_with_clock_mask()` はクロックゲーティングと `SLEEPDEEP` をスキップして通常の `__wfi()` に縮退する。

## 関連概念
- [power-mgmt-api](../api-specs/power-mgmt-api.md)
- [stdio-conditional-compilation-convention](../conventions/stdio-conditional-compilation-convention.md)
- [ntp-sync-and-resync-policy](../domain-rules/ntp-sync-and-resync-policy.md)
- [epd-busy-irq-sleep-waiting](./epd-busy-irq-sleep-waiting.md)
