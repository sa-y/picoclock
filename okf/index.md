---
id: picoclock-okf-index
type: convention
tags: [picoclock, okf, index]
status: active
source_files: [src/app_config.h, src/epd_ssd1680.c, src/epd_ssd1680.h, src/graphics.c, src/graphics.h, src/main.c, src/ntp_client.c, src/ntp_client.h, src/power_mgmt.c, src/power_mgmt.h, src/runtime_config.c, src/runtime_config.h]
---

# PicoClock Open Knowledge Format (OKF) 知識ベース インデックス

## 概要
`src/` 配下の全 12 ソースファイルを 1 概念 1 ファイル（Atomic Concepts）原則で構造化した PicoClock の知識ベース。仕様変更・機能追加・バグ修正時は本インデックスから関連概念を辿り、実装後に該当ファイルを同期更新する。

## カテゴリ別ドキュメント一覧

### Data Models (`data-models/`)
- [runtime-config-blob](./data-models/runtime-config-blob.md) — Flash 末尾セクタに格納する 256 バイト固定長バイナリ構造体定義
- [runtime-config-model](./data-models/runtime-config-model.md) — メモリ上の有効設定構造体 `runtime_config_t` とシングルトン状態
- [clock-state-model](./data-models/clock-state-model.md) — `clock_state_t`、フレームバッファ、`s_minute_tick`、同一分判定
- [gfx-canvas-model](./data-models/gfx-canvas-model.md) — `gfx_canvas_t` と SSD1680 1bpp フレームバッファ仕様
- [ntp-client-state-model](./data-models/ntp-client-state-model.md) — `ntp_state_t`、`ntp_dns_token_t` と静的リングバッファ

### Domain Rules (`domain-rules/`)
- [clock-lifecycle-and-main-loop](./domain-rules/clock-lifecycle-and-main-loop.md) — 起動シーケンス、初回 NTP リトライループ、毎分メインループ
- [runtime-config-validation-and-fallback](./domain-rules/runtime-config-validation-and-fallback.md) — 全 16 項目の検証ルールとデフォルト全量フォールバック
- [epd-refresh-policy](./domain-rules/epd-refresh-policy.md) — 全画面/部分更新の判定、自己回復、基準 RAM 同期、即時スリープ
- [ntp-sync-and-resync-policy](./domain-rules/ntp-sync-and-resync-policy.md) — クロック周波数切替、リトライ戦略、定期再同期、RTC ラッチ待ち
- [ntp-packet-validation-and-era-conversion](./domain-rules/ntp-packet-validation-and-era-conversion.md) — NTP 送受信パケット検証と Era 0 / Era 1 時刻変換
- [display-coordinate-and-ui-layout](./domain-rules/display-coordinate-and-ui-layout.md) — 論理→ネイティブ座標変換、180° 回転、ステータス/時計画面レイアウト

### API Specifications (`api-specs/`)
- [runtime-config-api](./api-specs/runtime-config-api.md) — 実行時設定ロード・検証・CRC-32 API
- [epd-ssd1680-driver-api](./api-specs/epd-ssd1680-driver-api.md) — SSD1680 ドライバ API、ピン配置、コマンド仕様
- [graphics-rendering-api](./api-specs/graphics-rendering-api.md) — 1bpp 描画 API、5×7 ASCII フォント、7 セグメントビットマスク
- [ntp-client-api](./api-specs/ntp-client-api.md) — `ntp_sync_datetime()` と lwIP スレッドセーフ境界
- [power-mgmt-api](./api-specs/power-mgmt-api.md) — クロック切替・ディープスリープ API と `sleep_en` ビットマスク

### Architecture Decisions (`architecture-decisions/`)
- [rp2040-clock-and-deep-sleep-strategy](./architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md) — 12 MHz / 125 MHz 動的切替、RTC XOSC 化、ペリフェラル追従
- [flash-last-sector-config-storage](./architecture-decisions/flash-last-sector-config-storage.md) — ファイルシステム不要の Flash 末尾セクタ設定格納
- [epd-busy-irq-sleep-waiting](./architecture-decisions/epd-busy-irq-sleep-waiting.md) — GPIO レベル割り込みとタイマーアラームによる BUSY 待機
- [dns-generation-token-isolation](./architecture-decisions/dns-generation-token-isolation.md) — 世代 ID とトークンリングバッファによる遅延 DNS 応答隔離
- [stateless-wifi-session-per-sync](./architecture-decisions/stateless-wifi-session-per-sync.md) — 同期ごとのステートレス Wi-Fi セッションと表示優先更新

### Conventions (`conventions/`)
- [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md) — コンパイル時マクロ、`-D` 上書き規約、`_Static_assert`
- [interrupt-flag-sleep-synchronization](./conventions/interrupt-flag-sleep-synchronization.md) — lost wakeup 防止フラグ同期とレベル割り込み自己無効化
- [stdio-conditional-compilation-convention](./conventions/stdio-conditional-compilation-convention.md) — UART / USB stdio 有効時の条件コンパイルと省電力縮退

## ソースファイル別 逆引きマトリクス

| ソースファイル | 関連 OKF ドキュメント |
| :--- | :--- |
| `src/app_config.h` | [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md), [runtime-config-model](./data-models/runtime-config-model.md), [clock-lifecycle-and-main-loop](./domain-rules/clock-lifecycle-and-main-loop.md), [runtime-config-validation-and-fallback](./domain-rules/runtime-config-validation-and-fallback.md), [epd-refresh-policy](./domain-rules/epd-refresh-policy.md), [ntp-sync-and-resync-policy](./domain-rules/ntp-sync-and-resync-policy.md), [epd-ssd1680-driver-api](./api-specs/epd-ssd1680-driver-api.md) |
| `src/main.c` | [clock-state-model](./data-models/clock-state-model.md), [clock-lifecycle-and-main-loop](./domain-rules/clock-lifecycle-and-main-loop.md), [epd-refresh-policy](./domain-rules/epd-refresh-policy.md), [ntp-sync-and-resync-policy](./domain-rules/ntp-sync-and-resync-policy.md), [display-coordinate-and-ui-layout](./domain-rules/display-coordinate-and-ui-layout.md), [rp2040-clock-and-deep-sleep-strategy](./architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md), [stateless-wifi-session-per-sync](./architecture-decisions/stateless-wifi-session-per-sync.md), [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md), [interrupt-flag-sleep-synchronization](./conventions/interrupt-flag-sleep-synchronization.md), [stdio-conditional-compilation-convention](./conventions/stdio-conditional-compilation-convention.md) |
| `src/runtime_config.h` | [runtime-config-blob](./data-models/runtime-config-blob.md), [runtime-config-model](./data-models/runtime-config-model.md), [runtime-config-validation-and-fallback](./domain-rules/runtime-config-validation-and-fallback.md), [runtime-config-api](./api-specs/runtime-config-api.md), [flash-last-sector-config-storage](./architecture-decisions/flash-last-sector-config-storage.md), [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md) |
| `src/runtime_config.c` | [runtime-config-blob](./data-models/runtime-config-blob.md), [runtime-config-model](./data-models/runtime-config-model.md), [runtime-config-validation-and-fallback](./domain-rules/runtime-config-validation-and-fallback.md), [runtime-config-api](./api-specs/runtime-config-api.md), [flash-last-sector-config-storage](./architecture-decisions/flash-last-sector-config-storage.md), [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md), [stdio-conditional-compilation-convention](./conventions/stdio-conditional-compilation-convention.md) |
| `src/epd_ssd1680.h` | [gfx-canvas-model](./data-models/gfx-canvas-model.md), [display-coordinate-and-ui-layout](./domain-rules/display-coordinate-and-ui-layout.md), [epd-ssd1680-driver-api](./api-specs/epd-ssd1680-driver-api.md), [compile-time-config-macro-convention](./conventions/compile-time-config-macro-convention.md) |
| `src/epd_ssd1680.c` | [epd-refresh-policy](./domain-rules/epd-refresh-policy.md), [epd-ssd1680-driver-api](./api-specs/epd-ssd1680-driver-api.md), [rp2040-clock-and-deep-sleep-strategy](./architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md), [epd-busy-irq-sleep-waiting](./architecture-decisions/epd-busy-irq-sleep-waiting.md), [interrupt-flag-sleep-synchronization](./conventions/interrupt-flag-sleep-synchronization.md) |
| `src/graphics.h` | [gfx-canvas-model](./data-models/gfx-canvas-model.md), [graphics-rendering-api](./api-specs/graphics-rendering-api.md) |
| `src/graphics.c` | [gfx-canvas-model](./data-models/gfx-canvas-model.md), [display-coordinate-and-ui-layout](./domain-rules/display-coordinate-and-ui-layout.md), [graphics-rendering-api](./api-specs/graphics-rendering-api.md) |
| `src/ntp_client.h` | [ntp-client-api](./api-specs/ntp-client-api.md) |
| `src/ntp_client.c` | [ntp-client-state-model](./data-models/ntp-client-state-model.md), [ntp-sync-and-resync-policy](./domain-rules/ntp-sync-and-resync-policy.md), [ntp-packet-validation-and-era-conversion](./domain-rules/ntp-packet-validation-and-era-conversion.md), [ntp-client-api](./api-specs/ntp-client-api.md), [dns-generation-token-isolation](./architecture-decisions/dns-generation-token-isolation.md), [stateless-wifi-session-per-sync](./architecture-decisions/stateless-wifi-session-per-sync.md) |
| `src/power_mgmt.h` | [power-mgmt-api](./api-specs/power-mgmt-api.md), [rp2040-clock-and-deep-sleep-strategy](./architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md) |
| `src/power_mgmt.c` | [power-mgmt-api](./api-specs/power-mgmt-api.md), [rp2040-clock-and-deep-sleep-strategy](./architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md), [epd-busy-irq-sleep-waiting](./architecture-decisions/epd-busy-irq-sleep-waiting.md), [interrupt-flag-sleep-synchronization](./conventions/interrupt-flag-sleep-synchronization.md), [stdio-conditional-compilation-convention](./conventions/stdio-conditional-compilation-convention.md) |
