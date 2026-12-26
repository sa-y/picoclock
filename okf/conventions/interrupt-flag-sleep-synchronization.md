---
id: interrupt-flag-sleep-synchronization
type: convention
tags: [interrupt, deep-sleep, concurrency, rp2040]
status: active
source_files: [src/main.c, src/power_mgmt.c, src/epd_ssd1680.c]
---

# 割り込みフラグとディープスリープ同期規約

## 概要
RP2040 の `SLEEPDEEP` + `__wfi()` 待機において、フラグ検査からスリープ突入までのわずかな隙間に割り込みが発生して永久待機に陥る（lost wakeup）のを防ぐための同期パターン。

## 標準パターン

### 1. ハードウェア状態読み出し前のフラグクリア
`src/main.c` のメインループでは、`rtc_get_datetime(&now)` を呼ぶ**前**に `s_minute_tick = false` とする。これにより、RTC 読み出し中や比較中に分境界アラームが発火してもフラグが `true` のまま残り、直後のスリープで即座に起床できる。

### 2. 割り込み禁止下でのダブルチェックと `__wfi()`
`src/power_mgmt.c` の `sleep_with_clock_mask()` は以下の手順を厳守する。
1. `flush_stdio_uart()` で UART 送信バッファを空にする。
2. `while (!*flag)` ループ内で以下を実行する。
   - `uint32_t irq_state = save_and_disable_interrupts();`
   - `if (!*flag)` を再検査する。
   - `*flag` が偽（未完了）の場合のみ、`sleep_en0` / `sleep_en1` / `scb_hw->scr` を退避し、クロックマスクと `M0PLUS_SCR_SLEEPDEEP_BITS` を設定して `__wfi()` を実行、復帰直後にレジスタを復元する。
   - `restore_interrupts(irq_state);`

> 割り込み禁止中に発生した有効な割り込みは NVIC に保留（ペンディング）され、`__wfi()` を即座に解除するため、取りこぼしが発生しない。

### 3. レベル割り込みの自己無効化と ACK
`GPIO_IRQ_LEVEL_LOW` を使う `epd_busy_irq_handler()` では、ハンドラ内で**必ず**以下を行う。
1. `gpio_set_irq_enabled(EPD_PIN_BUSY, GPIO_IRQ_LEVEL_LOW, false)` で割り込みを自己無効化する（Low 継続中の割り込みストーム防止）。
2. `gpio_acknowledge_irq(EPD_PIN_BUSY, events)` でイベントを ACK する。
3. `s_epd_wait_done = true` を設定する。

## 関連概念
- [power-mgmt-api](../api-specs/power-mgmt-api.md)
- [epd-busy-irq-sleep-waiting](../architecture-decisions/epd-busy-irq-sleep-waiting.md)
- [clock-lifecycle-and-main-loop](../domain-rules/clock-lifecycle-and-main-loop.md)
