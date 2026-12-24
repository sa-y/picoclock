---
id: runtime-config-blob
type: data-model
tags: [runtime-config, flash, binary-format, crc32]
status: active
source_files: [src/runtime_config.h, src/runtime_config.c]
---

# Runtime Config Blob バイナリレイアウト (`runtime_config_blob_t`)

## 概要
再ビルド不要で実行時設定を変更するために、RP2040 Flash 末尾の 4 KB セクタ先頭へ格納される 256 バイト固定長のバイナリ構造体定義。リトルエンディアン・自然アラインメントで配置され、IEEE 802.3 CRC-32 で整合性を保護する。

## 配置アドレスとサイズ制約

| 項目 | 値 / 定義 |
| :--- | :--- |
| セクタサイズ (`RUNTIME_CONFIG_SECTOR_SIZE`) | `4096` バイト (`4 KB`) |
| 配置アドレス (`CONFIG_FLASH_ADDR`) | `XIP_BASE + PICO_FLASH_SIZE_BYTES - 4096`（2 MB Pico W では `0x101FF000`） |
| 構造体サイズ | ちょうど `256` バイト |
| エンディアン / 配置 | リトルエンディアン、自然アラインメント（パディングなし） |
| コンパイル時前提 | `PICO_FLASH_SIZE_BYTES >= RUNTIME_CONFIG_SECTOR_SIZE` |

## フィールド定義

| オフセット | 型 | サイズ | フィールド名 | 定数 / 制約 |
| ---: | :--- | ---: | :--- | :--- |
| `0` | `uint8_t[8]` | 8 | `magic` | `"PICOCFG1"` (`RUNTIME_CONFIG_MAGIC`, `RUNTIME_CONFIG_MAGIC_LEN = 8u`) |
| `8` | `uint16_t` | 2 | `version` | `1` (`RUNTIME_CONFIG_VERSION = 1u`) |
| `10` | `uint16_t` | 2 | `struct_size` | `256` (`sizeof(runtime_config_blob_t)`) |
| `12` | `uint32_t` | 4 | `crc32` | オフセット `16..255`（240 バイト）の IEEE CRC-32 |
| `16` | `uint32_t` | 4 | `wifi_auth` | 許可済み `CYW43_AUTH_*` 値（6 種） |
| `20` | `int32_t` | 4 | `timezone_offset_s` | `-43200`〜`50400` 秒 |
| `24` | `uint32_t` | 4 | `ntp_resync_minutes` | `1`〜`525600` 分 |
| `28` | `uint32_t` | 4 | `ntp_resync_retry_minutes` | `1`〜`525600` 分 |
| `32` | `uint16_t` | 2 | `ntp_port` | `>= 1` |
| `34` | `uint16_t` | 2 | `full_refresh_interval_min` | `60` の正の約数 |
| `36` | `uint8_t` | 1 | `epd_rotate_180` | `0` または `1` |
| `37` | `uint8_t[3]` | 3 | `reserved` | すべて `0` であること |
| `40` | `char[36]` | 36 | `wifi_ssid` | NUL 終端必須、最大長 `32`、最小長 `1` |
| `76` | `char[68]` | 68 | `wifi_password` | NUL 終端必須、最大長 `64`、最小長 `0`（`CYW43_AUTH_OPEN` 時）/ `1`（その他） |
| `144` | `char[112]` | 112 | `ntp_server` | NUL 終端必須、最大長 `111`、最小長 `1` |

### 文字列バッファ長と最大文字数

| 項目 | バッファサイズ定数 | 値 | 最大文字数定数 | 値 |
| :--- | :--- | ---: | :--- | ---: |
| Wi-Fi SSID | `RUNTIME_CONFIG_SSID_BUF_SIZE` | `36` | `RUNTIME_CONFIG_SSID_MAX_LEN` | `32` |
| Wi-Fi パスワード | `RUNTIME_CONFIG_PASSWORD_BUF_SIZE` | `68` | `RUNTIME_CONFIG_PASSWORD_MAX_LEN` | `64` |
| NTP サーバー | `RUNTIME_CONFIG_NTP_SERVER_BUF_SIZE` | `112` | `RUNTIME_CONFIG_NTP_SERVER_MAX_LEN` | `111` |

## CRC-32 仕様
- **対象範囲**: `offsetof(runtime_config_blob_t, wifi_auth)`（バイト `16`）から末尾（バイト `255`）までの `240` バイト。ヘッダ（`magic`, `version`, `struct_size`, `crc32`）は計算対象外。
- **アルゴリズム**: 初期値 `0xFFFFFFFFu`、反射多項式 `0xEDB88320u`、最終 XOR `0xFFFFFFFFu` の標準 IEEE 802.3 CRC-32（Python の `zlib.crc32()` と互換）。

## コンパイル時レイアウト保証
`src/runtime_config.h` において、C11 `_Static_assert` により以下をビルド時に強制検証している。
- `sizeof(runtime_config_blob_t) == 256u`
- `version` (8), `struct_size` (10), `crc32` (12), `wifi_auth` (16), `timezone_offset_s` (20), `ntp_resync_minutes` (24), `ntp_resync_retry_minutes` (28), `ntp_port` (32), `full_refresh_interval_min` (34), `epd_rotate_180` (36), `reserved` (37), `wifi_ssid` (40), `wifi_password` (76), `ntp_server` (144) の全オフセット一致

## 関連概念
- [runtime-config-model](./runtime-config-model.md)
- [runtime-config-validation-and-fallback](../domain-rules/runtime-config-validation-and-fallback.md)
- [runtime-config-api](../api-specs/runtime-config-api.md)
- [flash-last-sector-config-storage](../architecture-decisions/flash-last-sector-config-storage.md)
