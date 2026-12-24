---
id: epd-refresh-policy
type: domain-rule
tags: [e-paper, ssd1680, refresh, ghosting-prevention]
status: active
source_files: [src/main.c, src/epd_ssd1680.c, src/app_config.h]
---

# e-Paper リフレッシュポリシーと焼き付き対策

## 概要
SSD1680 e-Paper パネルのチラつき抑制、残像（ゴースト）除去、エラーからの自己回復、およびパネル寿命保護を両立するための画面更新・スリープ制御ルール。

## 全画面更新 vs 部分更新の判定条件
`update_clock_display()` は以下の論理和が真のとき**全画面更新（Full Refresh）**、偽のとき**部分更新（Partial Refresh）**を選択する。

```text
use_full = force_full || state->needs_full_refresh || ((dt->min % full_refresh_interval_minutes) == 0)
```

- **毎時 0 分基準の約数制約**: `full_refresh_interval_minutes`（デフォルト `60`）は `60` の正の約数でなければならない（例: `60` = 毎時 `:00`、`30` = `:00` / `:30`、`15` = `:00` / `:15` / `:30` / `:45`）。コンパイル時・実行時設定検証の両方で強制される。
- **強制全画面更新**: 初回 NTP 同期成功直後の時計描画は `force_full = true` で実行する。

## 失敗時の自己回復ルール
- **全画面更新失敗時**: `display_full_frame()` が `false`（初期化または更新の BUSY タイムアウト等）を返した場合、`state->needs_full_refresh = true` を維持し、次回更新で再度全画面更新を試みる。
- **部分更新失敗時**: `display_partial_frame()` が `false` を返した場合、`state->needs_full_refresh = true` をセットし、次回更新でリセット・再初期化を伴う全画面更新を強制する。
- いずれの場合も `state->last_displayed = *dt` は更新されるため、同一分内の再描画ループは発生しない。

## 部分更新用の基準 RAM 同期ルール
- `epd_display_full()` は、現在の白黒画像 RAM（コマンド `0x24`）だけでなく、前フレーム基準 RAM（RED RAM、コマンド `0x26`）にも**同一のフレームバッファ内容**を書き込む。
- これにより、以降の `epd_display_partial()` が差分更新を正しく実行し、残像を抑えることができる。

## パネル保護ルール（即時ディープスリープ）
- `display_full_frame()` および `display_partial_frame()` は、描画完了の成否に関わらず直後に必ず `epd_sleep()` を呼び出し、SSD1680 を Deep Sleep Mode 1（コマンド `0x10`, データ `0x01`）へ移行したうえで `100 ms` 待機する。

## 関連概念
- [epd-ssd1680-driver-api](../api-specs/epd-ssd1680-driver-api.md)
- [clock-state-model](../data-models/clock-state-model.md)
- [clock-lifecycle-and-main-loop](./clock-lifecycle-and-main-loop.md)
- [epd-busy-irq-sleep-waiting](../architecture-decisions/epd-busy-irq-sleep-waiting.md)
