---
id: stdio-conditional-compilation-convention
type: convention
tags: [stdio, debug, conditional-compilation, power-management]
status: active
source_files: [src/main.c, src/power_mgmt.c, src/runtime_config.c]
---

# stdio 条件コンパイル規約

## 概要
デフォルトの省電力ビルド（UART / USB stdio ともに無効）ではシリアル出力と関連クロックを完全に除去し、デバッグビルドでは選択された stdio 方式に応じて省電力制御を自動調整する規約。

## マクロ別の挙動マトリクス

| ビルド条件 | `src/main.c` | `src/runtime_config.c` | `src/power_mgmt.c` |
| :--- | :--- | :--- | :--- |
| 両方無効（デフォルト） | `stdio_init_all()` 呼び出しを除外 | 設定ロード結果の `printf()` を除外 | `clk_usb` / `pll_usb` 停止、`SLEEPDEEP` + クロックゲーティング有効、UART 待機・再設定なし |
| `LIB_PICO_STDIO_UART` 有効 | `stdio_init_all()` を実行 | 設定ロード結果を UART へ出力 | `clk_usb` / `pll_usb` 停止、`SLEEPDEEP` + クロックゲーティング維持。クロック切替・スリープ前に `uart_default_tx_wait_blocking()`、クロック切替後に `uart_set_baudrate(uart_default, PICO_DEFAULT_UART_BAUD_RATE)` を実行 |
| `LIB_PICO_STDIO_USB` 有効 | `stdio_init_all()` を実行 | 設定ロード結果を USB CDC へ出力 | USB 接続維持のため `clk_usb` / `pll_usb` を停止せず、`sleep_with_clock_mask()` はクロックゲーティング・`SLEEPDEEP` を行わず通常の `__wfi()` のみ実行 |

## 注意点
- `src/runtime_config.c` の成功ログは `ssid`, `auth`, `ntp_server:port`, `tz`, `resync`, `retry`, `full_refresh`, `rotate_180` を出力するが、**Wi-Fi パスワードは出力しない**。
- 省電力性能を含めて実機検証する場合は USB stdio ではなく UART stdio を使用する。

## 関連概念
- [rp2040-clock-and-deep-sleep-strategy](../architecture-decisions/rp2040-clock-and-deep-sleep-strategy.md)
- [power-mgmt-api](../api-specs/power-mgmt-api.md)
- [runtime-config-api](../api-specs/runtime-config-api.md)
