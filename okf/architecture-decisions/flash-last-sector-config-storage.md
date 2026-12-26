---
id: flash-last-sector-config-storage
type: architecture-decision
tags: [runtime-config, flash, persistence, architecture]
status: active
source_files: [src/runtime_config.h, src/runtime_config.c]
---

# Flash 末尾セクタへの固定長設定格納方式

## 概要
ファイルシステム（LittleFS 等）や Web/BLE 設定 UI をファームウェアに組み込まず、Flash 末尾の専用 4 KB セクタへ 256 バイト固定長・CRC 保護付きバイナリを配置することで、最小コードサイズ・再ビルド不要の設定更新・ファームウェア更新時の設定保持を実現する設計判断。

## 設計の根拠とトレードオフ
- **採用理由**:
  - 通常のファームウェア UF2 書き込みは先頭領域のみを上書きするため、Flash 末尾 4 KB セクタ（2 MB Pico W では `0x101FF000`）に置いた設定は再フラッシュ後も維持される。
  - デバイス側は XIP マップされた Flash を `memcpy()` で読み出すだけでよく、Flash 書換ドライバやファイルシステムが不要なためバイナリの肥大化や消費電力の増加を避けられる。
  - Python 等のホスト側ツールから標準ライブラリ（`zlib.crc32()` 等）だけで同一レイアウトの UF2 を生成できる。
- **安全性担保**:
  - リンカシンボル `__flash_binary_end` が `CONFIG_FLASH_ADDR` を超えていないかを実行時チェックし、ファームウェア肥大化による設定領域の誤読・破損を防止する。
  - ヘッダの `version`, `struct_size` および `reserved[3] == 0` 制約により、将来のスキーマ拡張時に旧形式・新形式を明確に判別できる。
- **制約 / トレードオフ**:
  - デバイス単体からの設定書き換え UI は持たない（BOOTSEL モードでの UF2 書き込みが前提）。
  - 設定が壊れている場合は自動修復せず、コンパイル時デフォルトへ全量フォールバックする。

## 関連概念
- [runtime-config-blob](../data-models/runtime-config-blob.md)
- [runtime-config-validation-and-fallback](../domain-rules/runtime-config-validation-and-fallback.md)
- [runtime-config-api](../api-specs/runtime-config-api.md)
