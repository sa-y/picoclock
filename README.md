# PicoClock

English | [日本語](README.ja.md)

A Wi-Fi NTP digital clock built with a Raspberry Pi Pico W and a Waveshare 2.13-inch e-Paper display.

On startup, it fetches the current time from an NTP server over Wi-Fi, then updates the display every minute using the internal RTC.

## Features

- **Wi-Fi + NTP Time Sync**: Syncs the time with an NTP server on startup and periodically over Wi-Fi, then disconnects immediately after syncing.
- **Landscape Display**: Shows the date (`yyyy/mm/dd`) and a large 7-segment-style clock (`HH:MM`).
- **Low-Flicker & Burn-In Prevention**: Combines minute-by-minute partial refreshes with periodic full refreshes and puts the display to deep sleep after each update.
- **Power Management**: Minimizes active clocks and uses RP2040 deep sleep between updates.

For detailed behavior, timing constants, and power-management design, see the OKF knowledge base at [okf/index.md](okf/index.md) (in Japanese).

## Hardware Requirements

- **Raspberry Pi Pico W**
- **Waveshare Pico-ePaper-2.13** (V4 / SSD1680, HAT form factor)

Uses the standard Waveshare Pico-ePaper-2.13 HAT pinout (SPI1). See [epd-ssd1680-driver-api.md](okf/api-specs/epd-ssd1680-driver-api.md) for the full pin mapping and SPI configuration.

## Prerequisites

- **Raspberry Pi Pico SDK** (tested with 2.3.1)
- **CMake** (3.13 or later)
- **ARM GCC Toolchain** / **Ninja**
- (Recommended) VS Code + Raspberry Pi Pico extension

## Setup and Build

### 1. Configure Wi-Fi Credentials

Open `src/app_config.h` and set your Wi-Fi SSID and password:

```c
#define WIFI_SSID     "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
```

> **Note**: If you publish your source code to GitHub or elsewhere, be careful not to commit `src/app_config.h` with your actual SSID and password.

### 2. Build

Run **Build** from the Raspberry Pi Pico extension in VS Code, or run the following commands in the project root:

```powershell
cmake -B build -G Ninja
cmake --build build
```

When the build succeeds, `build/picoclock.uf2` is generated.

### 3. Flash to Pico W

1. Hold the **BOOTSEL** button on the Raspberry Pi Pico W and connect it to your PC via USB.
2. Copy `build/picoclock.uf2` to the mounted `RPI-RP2` drive.
3. The Pico W will reboot automatically, show `Syncing NTP...` on the screen, and then display the current date and time.

## Customization

### Compile-Time Configuration (`src/app_config.h`)

Edit `src/app_config.h` (or override guarded macros via compiler `-D` flags) to customize Wi-Fi, NTP, refresh interval, display rotation, timeout, and SPI defaults. See [compile-time-config-macro-convention.md](okf/conventions/compile-time-config-macro-convention.md) and [runtime-config-model.md](okf/data-models/runtime-config-model.md) for the complete list of macros, default values, and constraints.

### Post-Build Configuration (No Recompile Needed)

Runtime settings can be updated without rebuilding by writing a config UF2 to the dedicated Flash sector. For the binary layout, configurable fields, validation rules, and fallback behavior, see [runtime-config-blob.md](okf/data-models/runtime-config-blob.md) and [runtime-config-validation-and-fallback.md](okf/domain-rules/runtime-config-validation-and-fallback.md).

1. Copy `tools/config.example.json` to `config.json` and edit your settings (`config.json` and `config.uf2` are ignored by `.gitignore`).
2. Generate a config UF2 using Python 3 (standard library only):

   ```powershell
   # Config-only UF2 (updates settings without erasing the firmware)
   python tools/make_config_uf2.py --config config.json -o config.uf2

   # Merged UF2 for one-shot initial flashing
   python tools/make_config_uf2.py --config config.json --merge build/picoclock.uf2 -o picoclock-configured.uf2
   ```

   You can also pass CLI overrides directly (CLI options override values from `--config`):

   ```powershell
   python tools/make_config_uf2.py --ssid "MyWiFi" --password "MyPassword" --tz-offset 32400 --rotate-180 -o config.uf2
   ```

3. Connect the Pico W in **BOOTSEL** mode and copy `config.uf2` (or the merged UF2) to the `RPI-RP2` drive. Future firmware-only updates (`build/picoclock.uf2`) preserve the settings stored in the last Flash sector.

#### Inspecting or Clearing the Config Sector

```powershell
# Inspect and verify CRC-32 (password is masked by default)
python tools/make_config_uf2.py --inspect config.uf2

# Include plaintext password in the output
python tools/make_config_uf2.py --inspect config.uf2 --show-password

# Generate an erased (all 0xFF) UF2 to revert to src/app_config.h defaults
python tools/make_config_uf2.py --clear -o clear_config.uf2
```

### Enabling UART / USB stdio for Debugging

UART and USB stdio are disabled by default to minimize power consumption. To view `printf` debug output, enable either UART or USB stdio in `CMakeLists.txt` and rebuild.

#### Option A: UART stdio (recommended for testing power-saving behavior)

1. Open `CMakeLists.txt` and set `pico_enable_stdio_uart` to `1`:

   ```cmake
   pico_enable_stdio_uart(picoclock 1)
   pico_enable_stdio_usb(picoclock 0)
   ```

2. Rebuild and flash `build/picoclock.uf2`:

   ```powershell
   cmake -B build -G Ninja
   cmake --build build
   ```

3. Connect a USB-to-UART adapter (3.3 V logic) to the default UART0 pins (`GP0` = TX, `GP1` = RX, `GND`) and open a serial terminal at **115200 bps (8N1)**.

#### Option B: USB stdio (no extra wiring required)

1. Open `CMakeLists.txt` and set `pico_enable_stdio_usb` to `1`:

   ```cmake
   pico_enable_stdio_uart(picoclock 0)
   pico_enable_stdio_usb(picoclock 1)
   ```

2. Rebuild and flash `build/picoclock.uf2`:

   ```powershell
   cmake -B build -G Ninja
   cmake --build build
   ```

3. Connect the Pico W to your PC via USB and open the virtual serial port (e.g., `COMx` on Windows, `/dev/ttyACM0` on Linux, or `/dev/cu.usbmodem*` on macOS) in a serial terminal.

> **Notes**:
> - `GP0` / `GP1` do not conflict with the e-Paper HAT pins.
> - Set both `pico_enable_stdio_uart` and `pico_enable_stdio_usb` back to `0` after debugging for minimum power consumption.
> - For how each stdio mode affects clocks, baud-rate handling, and deep sleep, see [stdio-conditional-compilation-convention.md](okf/conventions/stdio-conditional-compilation-convention.md).

## Technical Specification

Data models, domain rules, API specifications, architecture decisions, and coding conventions are maintained as the single source of truth in the Open Knowledge Format (OKF) knowledge base:

- [okf/index.md](okf/index.md) (written in Japanese)

## Project Structure

```text
.
├── CMakeLists.txt          # CMake build configuration
├── pico_sdk_import.cmake   # Pico SDK import script
├── lwipopts.h              # lwIP network stack configuration
├── LICENSE                 # Apache License 2.0
├── src/                    # Firmware sources (see okf/index.md for per-file specs)
├── okf/                    # Open Knowledge Format (OKF) specification knowledge base
└── tools/                  # Host-side utilities
    ├── make_config_uf2.py  # Config UF2 generator, merger, clearer, and inspector
    ├── config.example.json # Example configuration JSON
    └── test_make_config_uf2.py # Unit tests for make_config_uf2.py
```

## License

This project is licensed under the **Apache License 2.0**. See [LICENSE](LICENSE) for details.

Note that `pico_sdk_import.cmake` included in the build scripts is provided by Raspberry Pi (Trading) Ltd. under the **BSD 3-Clause License**.
