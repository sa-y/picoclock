---
id: power-mgmt-api
type: api-spec
tags: [power-management, rp2040, clock, deep-sleep, api]
status: active
source_files: [src/power_mgmt.h, src/power_mgmt.c]
---

# 省電力管理 API 仕様 (`power_mgmt`)

## 概要
RP2040 のクロック周波数切替（12 MHz XOSC / 125 MHz PLL_SYS）、未使用ペリフェラル停止、およびクロックゲーティング付きディープスリープ（`SLEEPDEEP` + `__wfi()`）を提供する API。

## 公開関数一覧

| シグネチャ | 動作仕様 |
| :--- | :--- |
| `void power_init(void)` | `clk_adc` を停止し、`clk_rtc` のソースを `XOSC`（12 MHz / 256 = 46,875 Hz）へ切替。`!LIB_PICO_STDIO_USB` 時は `clk_usb` と `pll_usb` を停止。最後に `power_set_clock_low()` を呼ぶ |
| `void power_set_clock_low(void)` | UART 送信完了待ち → `clk_sys` を `clk_ref`（12 MHz XOSC）へ切替 → `clk_peri` のクロック源を `clk_sys`（12 MHz）へ変更 → `pll_sys` 停止 → UART ボーレート再設定 |
| `void power_set_clock_normal(void)` | UART 送信完了待ち → `clk_sys` を `clk_ref` へ切替 → `pll_init(pll_sys, ...)` により 125 MHz で起動 → `clk_sys` / `clk_peri` を `PLL_SYS`（`SYS_CLK_HZ`）へ切替 → UART ボーレート再設定 |
| `void power_sleep_until_flag(const volatile bool *flag)` | `*flag` が `true` になるまで、RTC クロックのみ維持してディープスリープ待機 |
| `void power_sleep_until_io_or_timer(const volatile bool *flag)` | `*flag` が `true` になるまで、RTC / IO / PADS / システムタイマーを維持してディープスリープ待機 |
| `void power_sleep_ms(uint32_t ms)` | 指定ミリ秒だけ RTC とシステムタイマーを維持してディープスリープ待機。`ms == 0` は即リターン |

## スリープ関数別クロックゲーティングマスク
`LIB_PICO_STDIO_USB` が**無効**の場合に `clocks_hw->sleep_en0` / `sleep_en1` へ設定される値。USB stdio 有効時はクロックゲーティングと `SLEEPDEEP` を行わず、通常の `__wfi()` のみを実行する。

| 関数 | `sleep_en0` | `sleep_en1` | 主な用途 |
| :--- | :--- | :--- | :--- |
| `power_sleep_until_flag()` | `CLK_RTC_RTC` | `0` | 毎分の RTC アラーム待機 |
| `power_sleep_until_io_or_timer()` | `CLK_RTC_RTC \| CLK_SYS_IO \| CLK_SYS_PADS` | `CLK_SYS_TIMER` | e-Paper `BUSY` 割り込み・タイムアウト待機 |
| `power_sleep_ms()` | `CLK_RTC_RTC` | `CLK_SYS_TIMER` | NTP 初回リトライ待機、e-Paper スリープ安定待ち |

## 境界条件とフォールバック
- `power_sleep_ms(0)` はアラームを登録せず即リターンする。
- `power_sleep_ms()` で `add_alarm_in_ms()` が負値（アラームプール枯渇）を返した場合、通常の `sleep_ms(ms)` にフォールバックする。
- 正常時はスリープ解除後に `cancel_alarm(alarm)` を呼び出す。

## 関連概念
- [rp2040-clock-and-deep-sleep-strategy](../architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md)
- [interrupt-flag-sleep-synchronization](../conventions/interrupt-flag-sleep-synchronization.md)
- [stdio-conditional-compilation-convention](../conventions/stdio-conditional-compilation-convention.md)
