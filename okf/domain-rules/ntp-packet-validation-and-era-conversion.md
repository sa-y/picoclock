---
id: ntp-packet-validation-and-era-conversion
type: domain-rule
tags: [ntp, protocol, validation, y2036]
status: active
source_files: [src/ntp_client.c]
---

# NTP パケット検証と Era 0 / Era 1 時刻変換ルール

## 概要
スプーフィングや不正・未同期応答を排除するための NTP 応答パケット検証条件、および 2036 年問題（NTP 32 ビット秒ロールオーバー）に対応した Era 0 / Era 1 のローカル時刻変換ルール。

## 送信リクエストパケット仕様
- **パケット長**: `NTP_MSG_LEN = 48` バイト（ゼロ初期化）。
- **先頭バイト (`req[0]`)**: `0x1B`（`LI = 0`, `VN = 3`, `Mode = 3` Client）。
- **Transmit Timestamp（オフセット `40..47`, 8 バイト）**: `build_client_timestamp(s_dns_gen, state->tx_timestamp)` で生成した識別子を格納する。
  - `now_us = time_us_64()`
  - `hi = (uint32_t)(now_us >> 32) ^ gen`
  - `lo = (uint32_t)now_us`
  - `hi == 0 && lo == 0` の場合は `lo = 1` に補正し、ゼロタイムスタンプを回避する。
  - 値はビッグエンディアンで `tx_timestamp[0..7]` に格納する。

## 受信レスポンス検証ルール
受信コールバック（`ntp_recv_cb`）およびパーサ（`ntp_parse_response`）で以下をすべて満たす応答のみを受理する。不合格パケットは破棄し（`pbuf_free(p)`）、タイムアウトまで待機を継続する。

| 検証項目 | 条件 | 目的 |
| :--- | :--- | :--- |
| 重複受信防止 | `!state->ntp_done` | 最初の有効応答のみを採用 |
| 送信元 IP / ポート | `ip_addr_cmp(addr, &state->server_addr)` かつ `port == cfg->ntp_port` | 問い合わせ先サーバー以外を排除 |
| パケット長 | `p->tot_len >= 48` (`NTP_MSG_LEN`) | 長さ不足のパケットを排除 |
| Leap Indicator (`LI`) | `(b0 >> 6) & 0x03 != 3` (`NTP_LI_UNSYNC`) | 未同期サーバーを排除 |
| Mode | `b0 & 0x07 == 4` (`NTP_MODE_SERVER`) | サーバー応答モードのみ許可 |
| Stratum | `1 <= stratum <= 15` (`NTP_MAX_VALID_STRATUM`) | Kiss-o'-Death (`0`) や未同期 (`16+`) を排除 |
| Originate Timestamp | オフセット `24..31` の 8 バイトが送信時の `tx_timestamp` と完全一致 | リクエスト/レスポンス対応確認・なりすまし対策 |
| Transmit Timestamp 秒 | オフセット `40..43`（ビッグエンディアン `uint32_t`）が `!= 0` | 無効時刻排除 |

## NTP Era 0 / Era 1 時刻変換規則
1900 年から 1970 年までの秒数オフセット `NTP_DELTA = 2208988800UL` を境界値として、32 ビット NTP 秒を 64 ビット UNIX 秒へ展開する。

| 条件 | 対象期間 | 変換式 (`unix_sec`) |
| :--- | :--- | :--- |
| `ntp_sec >= 2208988800UL` | NTP Era 0（1970〜2036 年） | `(uint64_t)ntp_sec - NTP_DELTA` |
| `ntp_sec < 2208988800UL` | NTP Era 1（2036〜2104 年） | `(uint64_t)ntp_sec + (1ULL << 32) - NTP_DELTA` |

その後、`local_epoch = (time_t)unix_sec + tz_offset_s` を計算し、`gmtime_r(&local_epoch, &tm_val)` で `datetime_t` へ変換する（`year = tm_year + 1900`, `month = tm_mon + 1`, `day = tm_mday`, `dotw = tm_wday`, `hour = tm_hour`, `min = tm_min`, `sec = tm_sec`）。

## 関連概念
- [ntp-client-api](../api-specs/ntp-client-api.md)
- [ntp-client-state-model](../data-models/ntp-client-state-model.md)
- [ntp-sync-and-resync-policy](./ntp-sync-and-resync-policy.md)
