---
id: runtime-config-api
type: api-spec
tags: [runtime-config, api, crc32]
status: active
source_files: [src/runtime_config.h, src/runtime_config.c]
---

# Runtime Config API 仕様

## 概要
Flash 末尾セクタに保存された実行時設定 Blob の検証・デコード・IEEE CRC-32 計算、およびアプリケーション全体への有効設定提供を担う公開 API 仕様。

## 公開関数一覧

### `void runtime_config_init(void)`
- **機能**: `app_config.h` のデフォルト値をロード後、ファームウェア領域と重複していない場合のみ `CONFIG_FLASH_ADDR` から `runtime_config_blob_t` を読み出して検証し、有効であれば `s_config` を上書きする。
- **副作用**:
  - `s_config`, `s_initialized`, `s_loaded_from_flash` を更新する。
  - `LIB_PICO_STDIO_UART || LIB_PICO_STDIO_USB` が有効な場合、ロード結果（成功時はパスワードを除く全設定値、重複時または無効時は理由とアドレス）を `printf()` で出力する。

### `const runtime_config_t *runtime_config_get(void)`
- **機能**: 現在アクティブな `runtime_config_t` への不変ポインタを返す。
- **遅延初期化**: `s_initialized == false` の状態で呼ばれた場合、内部で自動的に `runtime_config_init()` を実行してから `&s_config` を返す。

### `bool runtime_config_is_from_flash(void)`
- **機能**: 現在のアクティブ設定が Flash 末尾セクタから正常に読み込まれたかどうかを返す（デフォルト値を使用中は `false`）。

### `uint32_t runtime_config_crc32(const void *data, size_t len)`
- **機能**: `data` から `len` バイトの標準 IEEE 802.3 CRC-32（初期値 `0xFFFFFFFFu`、反射多項式 `0xEDB88320u`、最終 XOR `0xFFFFFFFFu`）を計算して返す。Python の `zlib.crc32()` と互換。

### `bool runtime_config_parse_blob(const runtime_config_blob_t *blob, runtime_config_t *out_cfg)`
- **機能**: `blob` を全項目検証し、すべて合格した場合のみ `out_cfg` にデコード結果を書き込んで `true` を返す。
- **事前条件**: `blob != NULL && out_cfg != NULL`（いずれかが `NULL` の場合は `false` を返す）。
- **エラー時**: 検証失敗時は `out_cfg` を変更せずに `false` を返す。

## 関連概念
- [runtime-config-blob](../data-models/runtime-config-blob.md)
- [runtime-config-model](../data-models/runtime-config-model.md)
- [runtime-config-validation-and-fallback](../domain-rules/runtime-config-validation-and-fallback.md)
- [stdio-conditional-compilation-convention](../conventions/stdio-conditional-compilation-convention.md)
