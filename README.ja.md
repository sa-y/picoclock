# PicoClock

[English](README.md) | 日本語

Raspberry Pi Pico W と Waveshare 2.13 インチ e-Paper ディスプレイを組み合わせた、Wi-Fi NTP デジタル時計です。

起動時に Wi-Fi 経由で NTP サーバーから現在時刻を取得し、以降は1分ごとに画面を更新します。

## 主な機能

- **Wi-Fi + NTP 時刻同期**: 起動時および定期的に Wi-Fi 経由で NTP サーバーと時刻を同期し、完了後は Wi-Fi を切断します。
- **横向きデジタル表示**: 日付（`yyyy/mm/dd`）と大きな 7 セグ風フォントの時刻（`HH:MM`）を表示します。
- **低チラつき・焼き付き対策**: 毎分の部分更新と定期的な全画面更新を組み合わせ、更新後はディスプレイをディープスリープ状態にします。
- **省電力動作**: 未使用クロックを停止し、待機中は RP2040 のディープスリープを活用します。

動作仕様・各種定数・省電力設計の詳細は OKF 知識ベース [okf/index.md](okf/index.md) を参照してください。

## 必要なハードウェア
- **Raspberry Pi Pico W**
- **Waveshare Pico-ePaper-2.13**（V4 / SSD1680、HAT 型）

Waveshare Pico-ePaper-2.13 HAT 標準ピン配置（SPI1）を使用します。ピン配置および SPI 設定の詳細は [epd-ssd1680-driver-api.md](okf/api-specs/epd-ssd1680-driver-api.md) を参照してください。

## 開発環境・前提条件

- **Raspberry Pi Pico SDK**（2.3.1 で動作確認）
- **CMake**（3.13 以上）
- **ARM GCC ツールチェイン** / **Ninja**
- （推奨）VS Code + Raspberry Pi Pico 拡張機能

## セットアップとビルド

### 1. Wi-Fi 設定の編集

`src/app_config.h` を開き、Wi-Fi の SSID とパスワードを設定してください。

```c
#define WIFI_SSID     "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
```

> **注意**: ソースコードを GitHub 等に公開する場合は、実際の SSID やパスワードを記載した `src/app_config.h` をコミットしないようご注意ください。

### 2. ビルド

VS Code の Raspberry Pi Pico 拡張機能から **Build** を実行するか、プロジェクトルートで以下を実行します。

```powershell
cmake -B build -G Ninja
cmake --build build
```

ビルドが成功すると `build/picoclock.uf2` が生成されます。

### 3. Pico W への書き込み

1. Raspberry Pi Pico W の **BOOTSEL** ボタンを押しながら PC に USB 接続します。
2. マウントされたドライブ（`RPI-RP2`）に `build/picoclock.uf2` をコピーします。
3. 自動的に再起動し、画面に `Syncing NTP...` が表示されたあと現在日時が表示されます。

## カスタマイズ

### コンパイル時設定（`src/app_config.h`）

Wi-Fi・NTP・全画面更新間隔・画面回転・タイムアウト・SPI 設定のデフォルト値は `src/app_config.h` の編集（またはガード付きマクロへのコンパイラ `-D` フラグ指定）で変更できます。全マクロ一覧・デフォルト値・制約は [compile-time-config-macro-convention.md](okf/conventions/compile-time-config-macro-convention.md) および [runtime-config-model.md](okf/data-models/runtime-config-model.md) を参照してください。

### ビルド後の設定変更（再コンパイル不要）

専用 Flash セクタへ設定用 UF2 を書き込むことで、再ビルドせずに実行時設定を変更できます。バイナリ構造・設定可能項目・検証ルール・フォールバック動作の詳細は [runtime-config-blob.md](okf/data-models/runtime-config-blob.md) および [runtime-config-validation-and-fallback.md](okf/domain-rules/runtime-config-validation-and-fallback.md) を参照してください。

1. `tools/config.example.json` をコピーして `config.json` を作成し、内容を編集します（`config.json` や `config.uf2` は `.gitignore` 対象です）。
2. Python 3（標準ライブラリのみ）で設定用 UF2 を生成します。

   ```powershell
   # 設定専用の UF2 を生成（アプリ本体を保持したまま設定だけ更新）
   python tools/make_config_uf2.py --config config.json -o config.uf2

   # 初回書き込み用にファームウェアと結合した UF2 を生成
   python tools/make_config_uf2.py --config config.json --merge build/picoclock.uf2 -o picoclock-configured.uf2
   ```

   JSON ファイルを使わず CLI 引数のみで指定することもできます（`--config` と併用した場合は CLI 引数が優先されます）。

   ```powershell
   python tools/make_config_uf2.py --ssid "MyWiFi" --password "MyPassword" --tz-offset 32400 --rotate-180 -o config.uf2
   ```

3. Pico W を **BOOTSEL** モードで接続し、生成した `config.uf2`（または結合済み UF2）を `RPI-RP2` ドライブにコピーします。以降のファームウェア更新（`build/picoclock.uf2` のみの書き込み）でも末尾セクタの設定は保持されます。

#### UF2 の確認とデフォルトへのリセット

```powershell
# 設定内容と CRC-32 を確認（パスワードはデフォルトでマスク表示）
python tools/make_config_uf2.py --inspect config.uf2

# パスワードも含めて表示
python tools/make_config_uf2.py --inspect config.uf2 --show-password

# 設定セクタを消去し、src/app_config.h のデフォルト値に戻す UF2 を生成
python tools/make_config_uf2.py --clear -o clear_config.uf2
```

### デバッグ用に UART / USB stdio を有効にしてビルドする

省電力のため、デフォルトでは UART / USB の stdio 出力は無効になっています。`printf` によるデバッグログを確認したい場合は、`CMakeLists.txt` で UART または USB stdio を有効にしてビルドしてください。

#### 方法 A: UART stdio（省電力動作を含めて検証したい場合におすすめ）

1. `CMakeLists.txt` を開き、`pico_enable_stdio_uart` を `1` に変更します。

   ```cmake
   pico_enable_stdio_uart(picoclock 1)
   pico_enable_stdio_usb(picoclock 0)
   ```

2. 再ビルドして生成された `build/picoclock.uf2` を Pico W に書き込みます。

   ```powershell
   cmake -B build -G Ninja
   cmake --build build
   ```

3. USB-UART 変換アダプタ（3.3 V ロジック）をデフォルトの UART0 ピン（`GP0` = TX、`GP1` = RX、`GND`）に接続し、シリアルターミナルを **115200 bps（8N1）** で開きます。

#### 方法 B: USB stdio（追加配線なしで手軽に確認したい場合）

1. `CMakeLists.txt` を開き、`pico_enable_stdio_usb` を `1` に変更します。

   ```cmake
   pico_enable_stdio_uart(picoclock 0)
   pico_enable_stdio_usb(picoclock 1)
   ```

2. 再ビルドして生成された `build/picoclock.uf2` を Pico W に書き込みます。

   ```powershell
   cmake -B build -G Ninja
   cmake --build build
   ```

3. Pico W を PC に USB 接続し、認識された仮想シリアルポート（Windows では `COMx`、Linux では `/dev/ttyACM0`、macOS では `/dev/cu.usbmodem*` 等）をシリアルターミナルで開きます。

> **注意**:
> - `GP0` / `GP1` は e-Paper HAT の使用ピンと競合しません。
> - デバッグ完了後は省電力動作に戻すため、`pico_enable_stdio_uart` / `pico_enable_stdio_usb` ともに `0` に戻してください。
> - 各 stdio モードにおけるクロック制御・ボーレート再設定・ディープスリープの内部挙動は [stdio-conditional-compilation-convention.md](okf/conventions/stdio-conditional-compilation-convention.md) を参照してください。

## 仕様ドキュメント

データモデル・ドメインルール・API 仕様・設計判断・規約の正本は、Open Knowledge Format（OKF）知識ベースで管理しています。

- [okf/index.md](okf/index.md)

## ファイル構成

```text
.
├── CMakeLists.txt          # CMake ビルド設定
├── pico_sdk_import.cmake   # Pico SDK インポートスクリプト
├── lwipopts.h              # lwIP ネットワークスタック設定
├── LICENSE                 # Apache License 2.0
├── src/                    # ファームウェアのソース（ファイル別の仕様は okf/index.md を参照）
├── okf/                    # Open Knowledge Format (OKF) 仕様知識ベース
└── tools/                  # ホスト側ユーティリティ
    ├── make_config_uf2.py  # 設定 UF2 生成・結合・消去・検証スクリプト
    ├── config.example.json # 設定 JSON のサンプル
    └── test_make_config_uf2.py # make_config_uf2.py の単体テスト
```

## ライセンス

このプロジェクトは **Apache License 2.0** のもとで公開されています。詳細は [LICENSE](LICENSE) をご覧ください。

なお、ビルドスクリプトに含まれる `pico_sdk_import.cmake` は Raspberry Pi (Trading) Ltd. による **BSD 3-Clause License** で提供されています。
