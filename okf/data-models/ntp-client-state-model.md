---
id: ntp-client-state-model
type: data-model
tags: [ntp, lwip, dns, concurrency]
status: active
source_files: [src/ntp_client.c]
---

# NTP クライアント状態モデル (`ntp_state_t` / `ntp_dns_token_t`)

## 概要
lwIP の非同期 DNS 解決および UDP 受信コールバックと、メインコンテキストの同期待機ループ間でやり取りされる内部状態モデルと、遅延 DNS コールバック識別用トークン構造体の定義。

## `ntp_state_t` 構造体
単一の静的インスタンス `s_ntp_state` として管理され、`ntp_query_once()` 開始時に `cyw43_arch_lwip_begin()`〜`end()` 内でゼロクリアされる。

| フィールド名 | 型 | 役割 |
| :--- | :--- | :--- |
| `server_addr` | `ip_addr_t` | DNS 解決された NTP サーバーの IP アドレス。UDP 受信時の送信元 IP 照合にも使用 |
| `pcb` | `struct udp_pcb *` | アクティブな lwIP UDP PCB。送受信完了・タイムアウト後に必ず `udp_remove()` して `NULL` 化 |
| `active_gen` | `uint32_t` | 現在待機中の DNS クエリの世代 ID。待機中でないときは `0` |
| `tx_timestamp` | `uint8_t[8]` | 送信パケットの Transmit Timestamp（オフセット 40..47）に書き込んだ照合用識別子 |
| `dns_done` | `volatile bool` | DNS 解決（成功・失敗問わず）の完了フラグ |
| `dns_ok` | `volatile bool` | DNS 解決成功フラグ |
| `ntp_done` | `volatile bool` | 有効な NTP 応答パケットの受信完了フラグ |
| `ntp_ok` | `volatile bool` | 有効な NTP 応答のパース成功フラグ |
| `result` | `datetime_t` | パース済みのローカル時刻 |

## `ntp_dns_token_t` と静的リングバッファ

| 識別子 | 型 | 役割 |
| :--- | :--- | :--- |
| `ntp_dns_token_t` | `struct { uint32_t gen; }` | `dns_gethostbyname()` のコールバック引数 `arg` に渡す世代トークン |
| `s_dns_tokens` | `ntp_dns_token_t[NTP_MAX_ATTEMPTS]` | 動的確保を避けるための静的リングバッファ（デフォルト 3 要素） |
| `s_dns_token_idx` | `size_t` | 次に割り当てるリングバッファのインデックス（`(idx + 1) % NTP_MAX_ATTEMPTS`） |
| `s_dns_gen` | `uint32_t` | 単調増加する DNS 世代カウンタ。オーバーフローで `0` になった場合は `0` を飛ばして `1` とする |

> `s_dns_gen` は `build_client_timestamp()` にも渡され、NTP リクエストの `tx_timestamp` の上位 32 ビットに XOR で合成される。

## 関連概念
- [ntp-client-api](../api-specs/ntp-client-api.md)
- [ntp-packet-validation-and-era-conversion](../domain-rules/ntp-packet-validation-and-era-conversion.md)
- [dns-generation-token-isolation](../architecture-decisions/dns-generation-token-isolation.md)
