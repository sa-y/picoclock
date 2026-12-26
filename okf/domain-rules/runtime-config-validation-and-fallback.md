---
id: runtime-config-validation-and-fallback
type: domain-rule
tags: [runtime-config, validation, flash, security]
status: active
source_files: [src/runtime_config.c, src/runtime_config.h, src/app_config.h]
---

# 実行時設定の検証ルールとフォールバック規約

## 概要
Flash 末尾セクタに格納された `runtime_config_blob_t` を安全に検証・適用するためのルールと、異常時・重複時に部分適用を行わずコンパイル時デフォルトへ全量フォールバックする規約。

## ロード優先順位とバイナリ重複防止
1. まず `runtime_config_load_defaults()` で `app_config.h` の全コンパイル時デフォルト値を `s_config` にロードし、`s_loaded_from_flash = false` とする。
2. リンカシンボル `__flash_binary_end` を確認し、`(uintptr_t)__flash_binary_end <= CONFIG_FLASH_ADDR` の場合のみ Flash 末尾セクタ先頭から `runtime_config_blob_t` を読み出す。
   - ファームウェアが設定セクタと重複している場合は読み出しを行わず、デフォルト値を維持する。
3. `runtime_config_parse_blob()` がすべての検証に合格した場合のみ、`s_config` を一括上書きし、`s_loaded_from_flash = true` とする。

## 全検証ルール（`runtime_config_parse_blob`）
以下の項目を上から順に検証し、1 つでも失敗したら即座に `false` を返す（`out_cfg` は変更しない）。

| 順序 | 対象 | 合格条件 |
| ---: | :--- | :--- |
| 1 | ポインタ | `blob != NULL && out_cfg != NULL` |
| 2 | `magic` | 先頭 8 バイトが `"PICOCFG1"` と完全一致 |
| 3 | `version` | `1` (`RUNTIME_CONFIG_VERSION`) と一致 |
| 4 | `struct_size` | `256` (`sizeof(runtime_config_blob_t)`) と一致 |
| 5 | `crc32` | オフセット `16..255`（240 バイト）の IEEE CRC-32 計算値と一致 |
| 6 | `wifi_auth` | 以下の許可リスト 6 種のいずれか |
| 7 | `reserved[0..2]` | 3 バイトすべてが `0` |
| 8 | `wifi_ssid` | バッファ 36 バイト以内に NUL 終端あり、文字長 `1..32` |
| 9 | `wifi_password` | バッファ 68 バイト以内に NUL 終端あり、文字長 `0..64`（`CYW43_AUTH_OPEN` 時）/ `1..64`（その他） |
| 10 | `ntp_server` | バッファ 112 バイト以内に NUL 終端あり、文字長 `1..111` |
| 11 | `ntp_port` | `>= 1` |
| 12 | `timezone_offset_s` | `-43200`（UTC-12）〜 `50400`（UTC+14） |
| 13 | `ntp_resync_minutes` | `1` 〜 `525600`（1 年） |
| 14 | `ntp_resync_retry_minutes` | `1` 〜 `525600`（1 年） |
| 15 | `full_refresh_interval_min` | `!= 0` かつ `60 % full_refresh_interval_min == 0`（60 の正の約数） |
| 16 | `epd_rotate_180` | `0` または `1` |

### 許可される `wifi_auth` 値
- `CYW43_AUTH_OPEN`
- `CYW43_AUTH_WPA_TKIP_PSK`
- `CYW43_AUTH_WPA2_AES_PSK`
- `CYW43_AUTH_WPA2_MIXED_PSK`
- `CYW43_AUTH_WPA3_SAE_AES_PSK`
- `CYW43_AUTH_WPA3_WPA2_AES_PSK`

## 全量フォールバック原則
- 検証は全項目アトミックに扱われ、無効なフィールドだけデフォルトで補完するといった部分適用は行わない。
- いずれかの検証が失敗した場合、あるいは Flash セクタが未書き込み（消去済み `0xFF`）の場合、アプリケーションは `app_config.h` のデフォルト設定で起動を継続する。

## 関連概念
- [runtime-config-blob](../data-models/runtime-config-blob.md)
- [runtime-config-model](../data-models/runtime-config-model.md)
- [runtime-config-api](../api-specs/runtime-config-api.md)
- [flash-last-sector-config-storage](../architecture-decisions/flash-last-sector-config-storage.md)
