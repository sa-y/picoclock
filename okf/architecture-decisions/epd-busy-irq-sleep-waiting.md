---
id: epd-busy-irq-sleep-waiting
type: architecture-decision
tags: [e-paper, power-management, interrupt, architecture]
status: active
source_files: [src/epd_ssd1680.c, src/power_mgmt.c]
---

# e-Paper BUSY 信号の割り込み・ディープスリープ待機

## 概要
SSD1680 のリフレッシュ処理中に発生する数秒間の `BUSY` 待機を、CPU ビジーループや短いポーリングスリープではなく、GPIO レベル割り込みとタイマーアラームを組み合わせたディープスリープ待機で処理する設計判断。

## 設計内容
`epd_wait_busy()` は以下のフローで待機する。
1. 既に `gpio_get(EPD_PIN_BUSY) == 0` であれば即座に `true` を返す（不要なアラーム・割り込み設定を回避）。
2. `s_epd_wait_done = false` とし、`add_alarm_in_ms(EPD_BUSY_TIMEOUT_MS, epd_timeout_alarm_cb, NULL, true)` で 10 秒の安全タイムアウトを設定する。
3. アラーム登録成功時（`alarm > 0`）:
   - `EPD_PIN_BUSY`（`GP13`）の `GPIO_IRQ_LEVEL_LOW` 割り込みを有効化する。
   - `power_sleep_until_io_or_timer(&s_epd_wait_done)` で RTC / IO / PADS / システムタイマー以外のクロックを止めて待機する。
   - 復帰後、必ず割り込みを無効化し、`cancel_alarm(alarm)` でタイマーを解除する。
4. 最終的に `gpio_get(EPD_PIN_BUSY) == 0` の結果を戻り値として返す。

### Raw 割り込みハンドラ (`epd_busy_irq_handler`)
- `gpio_add_raw_irq_handler()` で登録する。
- `GPIO_IRQ_LEVEL_LOW` イベントを検知したら、**レベル割り込みの連続発火を防ぐため即座に自身を無効化**し、`gpio_acknowledge_irq()` で ACK したうえで `s_epd_wait_done = true` を設定する。

### フォールバック（アラーム確保失敗時）
- `add_alarm_in_ms()` が負値を返した場合（`alarm < 0`）、`make_timeout_time_ms(EPD_BUSY_TIMEOUT_MS)` を期限として `sleep_ms(1)` ポーリングにフォールバックし、パネル故障時でもハングしないことを保証する。

## 関連概念
- [epd-ssd1680-driver-api](../api-specs/epd-ssd1680-driver-api.md)
- [power-mgmt-api](../api-specs/power-mgmt-api.md)
- [interrupt-flag-sleep-synchronization](../conventions/interrupt-flag-sleep-synchronization.md)
- [rp2040-clock-and-deep-sleep-strategy](./rp2040-clock-and-deep-sleep-strategy.md)
