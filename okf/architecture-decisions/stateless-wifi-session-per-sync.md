---
id: stateless-wifi-session-per-sync
type: architecture-decision
tags: [wifi, ntp, power-management, architecture]
status: active
source_files: [src/ntp_client.c, src/main.c]
---

# 同期ごとのステートレス Wi-Fi セッションと表示優先更新

## 概要
Wi-Fi を常時接続せず NTP 同期のたびに初期化・接続・切断・終了を完結させる設計と、毎分の画面更新を定期 NTP 再同期より先に実行することで通信遅延から時刻表示を守る設計判断。

## 設計内容

### 1. 同期ごとの完全初期化・終了
- `ntp_sync_datetime()` は呼び出しごとに `cyw43_arch_init()` → `cyw43_arch_enable_sta_mode()` → 接続 → NTP クエリ → `cyw43_arch_deinit()` を完結させる。
- **利点**:
  - 待機時（デフォルト 6 時間中ほぼ全期間）に CYW43439 無線チップおよび Wi-Fi ドライバの電力を完全に落とせる。
  - ルーター再起動や長時間切断に伴う接続状態の不整合や、再接続ステートマシンの複雑さを排除できる。

### 2. 画面更新を優先した毎分処理順序
- メインループで分が切り替わった際、**先に** `update_clock_display(&state, &now, false)` を実行し、**その後で** `resync_ntp_if_due(&state)` を実行する。
- **利点**: Wi-Fi 接続タイムアウト（最大 20 秒）や NTP リトライが走っていても、その分の時刻表示が遅れない。再同期によって分が変わるほど大きく補正された場合のみ、直後に再描画を行う。

## 関連概念
- [ntp-sync-and-resync-policy](../domain-rules/ntp-sync-and-resync-policy.md)
- [clock-lifecycle-and-main-loop](../domain-rules/clock-lifecycle-and-main-loop.md)
- [ntp-client-api](../api-specs/ntp-client-api.md)
