---
id: dns-generation-token-isolation
type: architecture-decision
tags: [ntp, dns, lwip, concurrency, architecture]
status: active
source_files: [src/ntp_client.c]
---

# DNS 世代トークンによる遅延コールバック隔離

## 概要
lwIP の `dns_gethostbyname()` はリクエストのキャンセル手段を持たず、タイムアウト後に前試行の DNS コールバックが遅延到着する恐れがある。動的メモリ確保を行わずにこの状態破壊を防ぐため、世代 ID と固定長トークンリングバッファでコールバックを隔離する設計判断。

## 設計内容
1. **単調増加の世代 ID (`s_dns_gen`)**:
   - `ntp_resolve_server()` が呼ばれるたびに `cyw43_arch_lwip_begin()`〜`end()` 内でインクリメントする。
   - 非待機状態を示すセンチネル値 `0` と衝突させないため、ロールオーバーで `0` になった場合は `0` を飛ばして `1` とする。
2. **静的トークンリングバッファ (`s_dns_tokens[NTP_MAX_ATTEMPTS]`)**:
   - 1 同期セッション内の最大試行回数（`NTP_MAX_ATTEMPTS = 3`）分の `ntp_dns_token_t` を静的確保し、巡回割り当てする。
   - スタック変数や単一の静的変数ではなく別スロットを渡すことで、タイムアウトした前試行のトークン値が直後の再試行によって上書きされるのを防ぐ。
3. **コールバック側での厳格照合 (`ntp_dns_cb`)**:
   - `token == NULL || token->gen != s_ntp_state.active_gen` の場合は古い（または待機中でない）コールバックとみなして即座に破棄する。
4. **待機終了時の無効化**:
   - タイムアウトまたは解決完了後、ロック内で `state->active_gen = 0` に戻し、遅延到着するコールバックを確実に無視する。

## 関連概念
- [ntp-client-state-model](../data-models/ntp-client-state-model.md)
- [ntp-client-api](../api-specs/ntp-client-api.md)
- [ntp-packet-validation-and-era-conversion](../domain-rules/ntp-packet-validation-and-era-conversion.md)
