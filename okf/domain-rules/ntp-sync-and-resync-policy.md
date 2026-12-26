---
id: ntp-sync-and-resync-policy
type: domain-rule
tags: [ntp, wifi, retry, rtc, power-management]
status: active
source_files: [src/main.c, src/ntp_client.c, src/app_config.h]
---

# NTP 同期・再同期および RTC 反映ポリシー

## 概要
Wi-Fi 接続を伴う NTP 時刻同期のクロック周波数切替、リトライ戦略、定期再同期スケジュール、および RP2040 RTC への時刻反映時のハードウェアラッチ待ちルール。

## クロック制御ラッパー (`sync_ntp_datetime`)
Wi-Fi / lwIP 通信時は CPU 性能を確保するため、必ず `src/main.c` のラッパー経由で同期を実行する。
1. `power_set_clock_normal()` で `clk_sys` / `clk_peri` を 125 MHz（`PLL_SYS`）へ引き上げ。
2. `ntp_sync_datetime(out_dt)` を実行。
3. 成否に関わらず `power_set_clock_low()` で 12 MHz XOSC（`PLL_SYS` 停止）へ復帰。

## 1 回の同期セッション内の接続・リトライ規則
1. `cyw43_arch_init()` で CYW43439 を初期化し、STA モードを有効化する。
2. オープン認証（`cfg->wifi_auth == CYW43_AUTH_OPEN`）かつパスワードが空文字列（`cfg->wifi_password[0] == '\0'`）の場合は、`cyw43_arch_wifi_connect_timeout_ms()` のパスワード引数に `NULL` を渡す。
3. Wi-Fi 接続タイムアウトは `WIFI_CONNECT_TIMEOUT_MS`（デフォルト `20000 ms`）。接続失敗時は即座に `cyw43_arch_deinit()` して `false` を返す。
4. 接続成功後、最大 `NTP_MAX_ATTEMPTS`（デフォルト `3` 回）まで `ntp_query_once()` を試行する。
   - 各クエリの DNS 解決タイムアウト・UDP 応答タイムアウトはともに `NTP_TIMEOUT_MS`（デフォルト `5000 ms`）。
   - 失敗し、かつ試行回数が残っている場合のみ `NTP_RETRY_DELAY_MS`（デフォルト `500 ms`）待機して再試行する。
5. 成否に関わらず終了前に必ず `cyw43_arch_deinit()` を呼び出す。

## 定期再同期規則 (`resync_ntp_if_due`)
- `state->minutes_until_resync > 0` の間は何もしない。
- `<= 0` に達したら `sync_ntp_datetime(&synced) && apply_rtc_datetime(&synced)` を実行する。
  - **成功時**: `state->minutes_until_resync` を `cfg->ntp_resync_minutes`（デフォルト `360` 分）へリセットする。取得した時刻が `state->last_displayed` と異なる分であれば、即座に `update_clock_display(state, &synced, false)` で表示を更新する。
  - **失敗時**: リトライ間隔を `retry = min(cfg->ntp_resync_retry_minutes, cfg->ntp_resync_minutes)` とし、`retry > 0 ? retry : 1` を `state->minutes_until_resync` に設定する（デフォルト `15` 分）。

## RTC 反映時のラッチ待ち規則 (`apply_rtc_datetime`)
- `rtc_set_datetime(dt)` の成功後、直ちに読み出すと更新前のレジスタ値が返る可能性があるため、`sleep_us(200)` で 200 μs 待機する。
  - `clk_rtc`（46,875 Hz）のレジスタラッチに必要な 3 サイクル（約 64 μs）以上を確保するためのマージン。
- 待機後に `rtc_get_datetime(dt)` で確定した時刻を読み戻し、その成否を返す。

## 関連概念
- [ntp-client-api](../api-specs/ntp-client-api.md)
- [ntp-packet-validation-and-era-conversion](./ntp-packet-validation-and-era-conversion.md)
- [stateless-wifi-session-per-sync](../architecture-decisions/stateless-wifi-session-per-sync.md)
- [rp2040-clock-and-deep-sleep-strategy](../architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md)
