---
id: compile-time-config-macro-convention
type: convention
tags: [configuration, macros, compile-time, c11]
status: active
source_files: [src/app_config.h, src/epd_ssd1680.h, src/main.c, src/runtime_config.h, src/runtime_config.c]
---

# コンパイル時設定マクロと `_Static_assert` 規約

## 概要
ビルド時のデフォルト設定・ハードウェアピン定義を `#ifndef` ガード付きマクロとして集約し、単位サフィックスと C11 `_Static_assert` によって誤設定や構造体レイアウト崩れをコンパイル時に検出する規約。

## マクロ一覧（`src/app_config.h`）

| マクロ名 | デフォルト値 | `-D` 上書き | 説明 |
| :--- | :--- | :--- | :--- |
| `WIFI_SSID` | `"YOUR_WIFI_SSID"` | 不可（無条件 `#define`） | デフォルト Wi-Fi SSID |
| `WIFI_PASSWORD` | `"YOUR_WIFI_PASSWORD"` | 不可（無条件 `#define`） | デフォルト Wi-Fi パスワード |
| `WIFI_AUTH` | `CYW43_AUTH_WPA2_AES_PSK` | 可 (`#ifndef`) | Wi-Fi 認証方式 |
| `WIFI_CONNECT_TIMEOUT_MS` | `20000` | 可 (`#ifndef`) | Wi-Fi 接続タイムアウト（ミリ秒） |
| `NTP_SERVER` | `"ntp.nict.jp"` | 可 (`#ifndef`) | NTP サーバーホスト名 |
| `NTP_PORT` | `123` | 可 (`#ifndef`) | NTP UDP ポート |
| `TIMEZONE_OFFSET_S` | `(9 * 3600)` | 可 (`#ifndef`) | UTC オフセット（秒） |
| `NTP_TIMEOUT_MS` | `5000` | 可 (`#ifndef`) | DNS / UDP タイムアウト（ミリ秒） |
| `NTP_MAX_ATTEMPTS` | `3` | 可 (`#ifndef`) | 1 同期あたりの最大試行回数 |
| `NTP_RETRY_DELAY_MS` | `500` | 可 (`#ifndef`) | 試行失敗時の待機時間（ミリ秒） |
| `NTP_INITIAL_RETRY_DELAY_MS` | `30000` | 可 (`#ifndef`) | 初回同期失敗時の待機時間（ミリ秒） |
| `NTP_RESYNC_MINUTES` | `360` | 可 (`#ifndef`) | 定期再同期間隔（分） |
| `NTP_RESYNC_RETRY_MINUTES` | `15` | 可 (`#ifndef`) | 定期再同期失敗時の再試行間隔（分） |
| `FULL_REFRESH_INTERVAL_MINUTES` | `60` | 可 (`#ifndef`) | 全画面更新間隔（分、60 の約数） |
| `EPD_ROTATE_180` | `0` | 可 (`#ifndef`) | 180° 上下反転表示フラグ（`0`/`1`） |
| `EPD_SPI_BAUDRATE` | `(4 * 1000 * 1000)` | 可 (`#ifndef`) | SPI1 ボーレート（bps） |
| `EPD_BUSY_TIMEOUT_MS` | `10000` | 可 (`#ifndef`) | BUSY 待機タイムアウト（ミリ秒） |

> `src/epd_ssd1680.h` のピン・SPI マクロ（`EPD_SPI_PORT`, `EPD_PIN_DC`, `EPD_PIN_CS`, `EPD_PIN_SCK`, `EPD_PIN_MOSI`, `EPD_PIN_RST`, `EPD_PIN_BUSY`）もすべて `#ifndef` ガード付きで `-D` 上書き可能。

## 命名規約
- 時間・間隔マクロには単位サフィックスを必ず付ける: ミリ秒は `_MS`、秒は `_S`、分は `_MINUTES`。

## C11 `_Static_assert` による不変条件保証
- `src/main.c`: `FULL_REFRESH_INTERVAL_MINUTES > 0 && (60 % FULL_REFRESH_INTERVAL_MINUTES) == 0`
- `src/runtime_config.h`: `sizeof(runtime_config_blob_t) == 256u` および全 14 フィールドの `offsetof` 検証
- `src/runtime_config.c`: `PICO_FLASH_SIZE_BYTES >= RUNTIME_CONFIG_SECTOR_SIZE`

## 関連概念
- [runtime-config-model](../data-models/runtime-config-model.md)
- [runtime-config-blob](../data-models/runtime-config-blob.md)
- [epd-ssd1680-driver-api](../api-specs/epd-ssd1680-driver-api.md)
