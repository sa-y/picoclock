---
id: ntp-client-api
type: api-spec
tags: [ntp, wifi, lwip, api]
status: active
source_files: [src/ntp_client.h, src/ntp_client.c]
---

# NTP クライアント API 仕様

## 概要
Raspberry Pi Pico W の CYW43439 Wi-Fi と lwIP（`pico_cyw43_arch_lwip_threadsafe_background`）を用いて NTP サーバーから時刻を取得し、ローカル時刻へ変換する単一エントリポイント API。

## 公開関数

### `bool ntp_sync_datetime(datetime_t *out_dt)`
- **機能**:
  1. `out_dt == NULL` なら即座に `false` を返す。
  2. `cyw43_arch_init()` → `cyw43_arch_enable_sta_mode()` → `cyw43_arch_wifi_connect_timeout_ms()` で Wi-Fi 接続を行う。
  3. 最大 `NTP_MAX_ATTEMPTS`（デフォルト `3`）回、DNS 解決と UDP NTP クエリを試行する。
  4. 成否に関わらず `cyw43_arch_deinit()` を呼び出して Wi-Fi ハードウェアを終了する。
- **戻り値**: 同期成功時 `true`（`out_dt` にローカル時刻を格納）、失敗時 `false`（`out_dt` は未変更）。
- **設定参照**: `runtime_config_get()` から `wifi_ssid`, `wifi_password`, `wifi_auth`, `ntp_server`, `ntp_port`, `timezone_offset_s` を取得する。
- **注意**: この関数自体は RP2040 のシステムクロックを変更しない。呼び出し側（`src/main.c`）で事前に 125 MHz へ引き上げ、復帰後に 12 MHz へ戻す必要がある。

## 内部処理と lwIP スレッドセーフ境界
バックグラウンド割り込みコンテキストの lwIP と排他制御するため、lwIP API および共有状態 `s_ntp_state` の操作はすべて `cyw43_arch_lwip_begin()` 〜 `cyw43_arch_lwip_end()` で保護される。

| 内部関数 | 役割 |
| :--- | :--- |
| `ntp_query_once()` | `s_ntp_state` をロック内でゼロクリアし、DNS 解決 → UDP 送受信を順次実行 |
| `ntp_resolve_server()` | 世代 ID 発行・トークン割当のうえ `dns_gethostbyname()` を呼び出し、`NTP_TIMEOUT_MS` 待機。完了後 `active_gen = 0` にリセット |
| `ntp_exchange_packet()` | `udp_new_ip_type(IPADDR_TYPE_ANY)` 生成、コールバック登録、48 バイト要求送信、`NTP_TIMEOUT_MS` 待機、`udp_remove()` による後処理 |
| `wait_for_flag_timeout()` | `NTP_POLL_INTERVAL_MS`（`20 ms`）間隔の `sleep_ms()` で `*flag` またはタイムアウト到達を待機 |

## 関連概念
- [ntp-client-state-model](../data-models/ntp-client-state-model.md)
- [ntp-sync-and-resync-policy](../domain-rules/ntp-sync-and-resync-policy.md)
- [ntp-packet-validation-and-era-conversion](../domain-rules/ntp-packet-validation-and-era-conversion.md)
- [dns-generation-token-isolation](../architecture-decisions/dns-generation-token-isolation.md)
- [stateless-wifi-session-per-sync](../architecture-decisions/stateless-wifi-session-per-sync.md)
