---
id: runtime-config-model
type: data-model
tags: [runtime-config, configuration, state]
status: active
source_files: [src/runtime_config.h, src/runtime_config.c, src/app_config.h]
---

# Runtime Config メモリモデル (`runtime_config_t`)

## 概要
アプリケーション実行中に各モジュールが参照する有効設定を保持するメモリ上のデータ構造。起動時に `app_config.h` のコンパイル時デフォルト値で初期化され、有効な Flash Blob が存在する場合はその内容で一括上書きされる。

## 構造体フィールドとデフォルト値

| フィールド名 | 型 | コンパイル時デフォルト (`app_config.h`) | 備考 |
| :--- | :--- | :--- | :--- |
| `wifi_ssid` | `char[36]` | `WIFI_SSID` (`"YOUR_WIFI_SSID"`) | NUL 終端文字列（最大 32 文字） |
| `wifi_password` | `char[68]` | `WIFI_PASSWORD` (`"YOUR_WIFI_PASSWORD"`) | NUL 終端文字列（最大 64 文字） |
| `wifi_auth` | `uint32_t` | `WIFI_AUTH` (`CYW43_AUTH_WPA2_AES_PSK`) | CYW43 認証方式 |
| `ntp_server` | `char[112]` | `NTP_SERVER` (`"ntp.nict.jp"`) | ホスト名または IP（最大 111 文字） |
| `ntp_port` | `uint16_t` | `NTP_PORT` (`123`) | UDP ポート番号 |
| `timezone_offset_s` | `int32_t` | `TIMEZONE_OFFSET_S` (`9 * 3600` = `32400`) | UTC からのオフセット秒（初期値 JST） |
| `ntp_resync_minutes` | `uint32_t` | `NTP_RESYNC_MINUTES` (`360`) | 通常時の NTP 再同期間隔（分） |
| `ntp_resync_retry_minutes` | `uint32_t` | `NTP_RESYNC_RETRY_MINUTES` (`15`) | 定期再同期失敗時のリトライ間隔（分） |
| `full_refresh_interval_minutes` | `uint16_t` | `FULL_REFRESH_INTERVAL_MINUTES` (`60`) | 毎時 0 分基準の全画面更新間隔（分） |
| `epd_rotate_180` | `bool` | `(EPD_ROTATE_180 != 0)` (`false`) | 180° 上下反転表示フラグ |

## `runtime_config_blob_t` との差異
- バイナリ構造体の `full_refresh_interval_min` は、メモリモデルでは `full_refresh_interval_minutes` にリネームされる。
- バイナリ構造体の `uint8_t epd_rotate_180`（`0` / `1`）は、メモリモデルでは `bool epd_rotate_180` に変換される。
- ヘッダ情報（`magic`, `version`, `struct_size`, `crc32`）および `reserved[3]` はメモリモデルには含まれない。

## モジュール内シングルトン状態
`src/runtime_config.c` は以下の静的変数で設定状態を保持する。

| 静的変数 | 型 | 初期値 | 役割 |
| :--- | :--- | :--- | :--- |
| `s_config` | `runtime_config_t` | ゼロ初期化 | アクティブな設定本体 |
| `s_initialized` | `bool` | `false` | `runtime_config_init()` 実行済みフラグ |
| `s_loaded_from_flash` | `bool` | `false` | Flash Blob からロード成功したかを示すフラグ |

## 関連概念
- [runtime-config-blob](./runtime-config-blob.md)
- [runtime-config-validation-and-fallback](../domain-rules/runtime-config-validation-and-fallback.md)
- [runtime-config-api](../api-specs/runtime-config-api.md)
- [compile-time-config-macro-convention](../conventions/compile-time-config-macro-convention.md)
