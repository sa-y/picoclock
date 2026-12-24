---
id: clock-state-model
type: data-model
tags: [clock, application-state, rtc]
status: active
source_files: [src/main.c]
---

# 時計アプリケーション状態モデル (`clock_state_t`)

## 概要
メインループ全体で保持する時計の表示履歴・リフレッシュ要否・NTP 再同期カウントダウンを表す状態モデル、および `src/main.c` が管理するフレームバッファと割り込みフラグの定義。

## `clock_state_t` フィールド定義

| フィールド名 | 型 | 初期値（初回 NTP 同期後） | 更新タイミング・意味 |
| :--- | :--- | :--- | :--- |
| `last_displayed` | `datetime_t` | 初回同期した `now` | `update_clock_display()` 完了時に描画した `dt` を記録。次回更新の重複判定に使用 |
| `needs_full_refresh` | `bool` | `false` | `update_clock_display()` で全画面更新または部分更新が失敗すると `true` になり、全画面更新が成功すると `false` に戻る |
| `minutes_until_resync` | `int` | `(int)cfg->ntp_resync_minutes` | 毎分 1 ずつ減算。`<= 0` で定期 NTP 再同期を実行し、成功時は `ntp_resync_minutes`、失敗時は `min(ntp_resync_retry_minutes, ntp_resync_minutes)`（最小 `1`）に再設定 |

## `src/main.c` の静的状態

| 静的変数 | 型 | 役割 |
| :--- | :--- | :--- |
| `frame_buf` | `uint8_t[EPD_BUFFER_SIZE]` | SSD1680 向けの `4000` バイト 1bpp フレームバッファ |
| `s_canvas` | `gfx_canvas_t` | `frame_buf` をラップする描画キャンバス。初期値は `rotate_180 = (EPD_ROTATE_180 != 0)` で、起動時に `cfg->epd_rotate_180` で上書きされる |
| `s_minute_tick` | `volatile bool` | RTC 毎分アラームコールバック（`rtc_alarm_callback`）が `true` をセットする起床フラグ |

## 分単位の同一判定 (`is_same_minute`)
2 つの `datetime_t` が同じ分であるかどうかは、以下の 5 フィールドの一致のみで判定する。`sec` および `dotw`（曜日）は比較対象外。

- `a->year == b->year`
- `a->month == b->month`
- `a->day == b->day`
- `a->hour == b->hour`
- `a->min == b->min`

## 関連概念
- [clock-lifecycle-and-main-loop](../domain-rules/clock-lifecycle-and-main-loop.md)
- [epd-refresh-policy](../domain-rules/epd-refresh-policy.md)
- [ntp-sync-and-resync-policy](../domain-rules/ntp-sync-and-resync-policy.md)
- [gfx-canvas-model](./gfx-canvas-model.md)
