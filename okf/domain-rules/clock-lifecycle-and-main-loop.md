---
id: clock-lifecycle-and-main-loop
type: domain-rule
tags: [clock, lifecycle, state-machine, rtc]
status: active
source_files: [src/main.c, src/app_config.h]
---

# 時計ライフサイクルとメインループ状態遷移

## 概要
電源投入から初回 NTP 時刻同期、毎分 RTC アラーム駆動の表示更新・定期再同期に至るアプリケーション全体の動作シーケンスと状態遷移ルール。

## 起動シーケンス
1. `LIB_PICO_STDIO_UART || LIB_PICO_STDIO_USB` が有効な場合のみ `stdio_init_all()` を呼ぶ。
2. `runtime_config_init()` を実行し、`runtime_config_get()->epd_rotate_180` を `s_canvas.rotate_180` へ反映する。
3. `power_init()` で未使用クロック停止・RTC クロック源切替・12 MHz 低電力モードへ移行する。
4. `rtc_init()` で RP2040 内蔵 RTC を初期化する。
5. ステータス画面 `"PicoClock"` / `"Syncing NTP..."` を全画面更新で描画する（戻り値は無視）。

## 初回 NTP 同期リトライループ
`sync_ntp_datetime(&now) && apply_rtc_datetime(&now)` が成功するまでループする。
- 失敗時、まだエラー画面の表示に成功していない場合（`!sync_err_shown`）のみ、`"NTP Sync Failed"` / `"Retrying in <N>s"`（`<N> = NTP_INITIAL_RETRY_DELAY_MS / 1000`、デフォルト `30`）を全画面描画し、描画の成否を `sync_err_shown` に記録する。
  - エラー画面の全画面更新自体が失敗した場合は、次回ループで再描画を試みる。
  - すでにエラー画面を表示済みの場合は、パネル保護と省電力のため再描画しない。
- `power_sleep_ms(NTP_INITIAL_RETRY_DELAY_MS)`（デフォルト 30 秒）でディープスリープ待機後に再試行する。

## 初回同期成功後の初期化
1. `clock_state_t` を `last_displayed = now`, `needs_full_refresh = false`, `minutes_until_resync = (int)cfg->ntp_resync_minutes` で初期化する。
2. `update_clock_display(&state, &now, true)` を実行し、`force_full = true` で現在時刻を全画面描画する。
3. 毎分 `sec == 0` に発火する RTC アラーム（`year = month = day = dotw = hour = min = -1, sec = 0`）を `rtc_alarm_callback` 付きで設定する。

## メインループ状態遷移
毎ループ以下の順序で実行する。

1. `s_minute_tick = false` と事前クリアする（RTC 読み出し中に発火した分境界アラームを取りこぼさないため）。
2. `rtc_get_datetime(&now)` を呼ぶ。取得失敗時は `power_sleep_until_flag(&s_minute_tick)` で待機し、次ループへ。
3. `is_same_minute(&now, &state.last_displayed)` が真なら `power_sleep_until_flag(&s_minute_tick)` で待機し、次ループへ。
4. 分が進んでいたら、`state.minutes_until_resync > 0` の場合のみ 1 減算する。
5. ブロッキングな NTP 通信より先に `update_clock_display(&state, &now, false)` を実行し、新しい分の時刻を遅滞なく表示する。
6. `resync_ntp_if_due(&state)` を実行し、再同期タイミングが到来していれば NTP 同期を行う。

## 関連概念
- [clock-state-model](../data-models/clock-state-model.md)
- [epd-refresh-policy](./epd-refresh-policy.md)
- [ntp-sync-and-resync-policy](./ntp-sync-and-resync-policy.md)
- [display-coordinate-and-ui-layout](./display-coordinate-and-ui-layout.md)
- [interrupt-flag-sleep-synchronization](../conventions/interrupt-flag-sleep-synchronization.md)
