#!/usr/bin/env python3
"""Generate, merge, clear, and inspect PicoClock runtime configuration UF2 files.

Uses only the Python 3 standard library. Targets the dedicated last 4 KB Flash
sector of a 2 MB Raspberry Pi Pico W (0x101FF000..0x101FFFFF).
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

# UF2 format constants
UF2_MAGIC_START0 = 0x0A324655
UF2_MAGIC_START1 = 0x9E5D5157
UF2_MAGIC_END = 0x0AB16F30
UF2_FLAG_FAMILY_ID_PRESENT = 0x00002000
RP2040_FAMILY_ID = 0xE48BFF56
UF2_BLOCK_SIZE = 512
UF2_PAYLOAD_MAX = 476
UF2_FLASH_PAGE_SIZE = 256
UF2_HEADER_STRUCT = struct.Struct("<8I")

# Pico W Flash layout constants
FLASH_BASE = 0x10000000
FLASH_SIZE = 2 * 1024 * 1024
FLASH_SECTOR_SIZE = 4096
CONFIG_FLASH_ADDR = FLASH_BASE + FLASH_SIZE - FLASH_SECTOR_SIZE  # 0x101FF000
CONFIG_FLASH_END = CONFIG_FLASH_ADDR + FLASH_SECTOR_SIZE  # 0x10200000
CONFIG_BLOCK_COUNT = FLASH_SECTOR_SIZE // UF2_FLASH_PAGE_SIZE  # 16

# Binary config blob format (must match src/runtime_config.h)
CONFIG_MAGIC = b"PICOCFG1"
CONFIG_VERSION = 1
SSID_BUF_SIZE = 36
SSID_MAX_LEN = 32
PASSWORD_BUF_SIZE = 68
PASSWORD_MAX_LEN = 64
NTP_SERVER_BUF_SIZE = 112
NTP_SERVER_MAX_LEN = 111
MAX_RESYNC_MINUTES = 525600
MIN_TZ_OFFSET_S = -43200
MAX_TZ_OFFSET_S = 50400

BLOB_STRUCT = struct.Struct("<8sHHIIiIIHHB3s36s68s112s")
assert BLOB_STRUCT.size == 256
PAYLOAD_OFFSET = 16

# CYW43_AUTH_* constants from pico-sdk cyw43_ll.h
AUTH_MODES: dict[str, int] = {
    "OPEN": 0x00000000,
    "WPA_TKIP_PSK": 0x00200002,
    "WPA2_AES_PSK": 0x00400004,
    "WPA2": 0x00400004,
    "WPA2_MIXED_PSK": 0x00400006,
    "WPA3_SAE_AES_PSK": 0x01000004,
    "WPA3": 0x01000004,
    "WPA3_WPA2_AES_PSK": 0x01400004,
}
AUTH_VALUE_TO_NAME: dict[int, str] = {
    0x00000000: "OPEN",
    0x00200002: "WPA_TKIP_PSK",
    0x00400004: "WPA2_AES_PSK",
    0x00400006: "WPA2_MIXED_PSK",
    0x01000004: "WPA3_SAE_AES_PSK",
    0x01400004: "WPA3_WPA2_AES_PSK",
}
VALID_FULL_REFRESH_VALUES = {1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60}

DEFAULTS: dict[str, Any] = {
    "wifi_ssid": None,
    "wifi_password": None,
    "wifi_auth": "WPA2_AES_PSK",
    "ntp_server": "ntp.nict.jp",
    "ntp_port": 123,
    "timezone_offset_s": 9 * 3600,
    "ntp_resync_minutes": 360,
    "ntp_resync_retry_minutes": 15,
    "full_refresh_interval_minutes": 60,
    "epd_rotate_180": False,
}
KNOWN_KEYS = set(DEFAULTS.keys())


class ConfigError(ValueError):
    """Raised when configuration values or UF2 contents are invalid."""


def parse_auth_mode(value: Any) -> int:
    if isinstance(value, bool):
        raise ConfigError(f"Invalid wifi_auth value: {value!r}")
    if isinstance(value, int):
        if value in AUTH_VALUE_TO_NAME:
            return value
        raise ConfigError(
            f"Unsupported wifi_auth integer value: 0x{value:08X}"
        )
    if isinstance(value, str):
        key = value.strip().upper()
        if key.startswith("CYW43_AUTH_"):
            key = key[len("CYW43_AUTH_") :]
        if key in AUTH_MODES:
            return AUTH_MODES[key]
        raise ConfigError(
            f"Unsupported wifi_auth {value!r}. Valid values: "
            + ", ".join(AUTH_VALUE_TO_NAME.values())
        )
    raise ConfigError(f"Invalid wifi_auth type: {type(value).__name__}")


def _require_int(name: str, value: Any, min_val: int, max_val: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{name} must be an integer, got {value!r}")
    if not (min_val <= value <= max_val):
        raise ConfigError(
            f"{name} must be in [{min_val}, {max_val}], got {value}"
        )
    return value


def _encode_cstr(
    name: str, value: Any, buf_size: int, min_len: int, max_len: int
) -> bytes:
    if not isinstance(value, str):
        raise ConfigError(f"{name} must be a string, got {type(value).__name__}")
    raw = value.encode("utf-8")
    if b"\x00" in raw:
        raise ConfigError(f"{name} must not contain NUL bytes")
    if len(raw) < min_len or len(raw) > max_len:
        raise ConfigError(
            f"{name} UTF-8 length must be {min_len}..{max_len} bytes, "
            f"got {len(raw)}"
        )
    return raw + b"\x00" * (buf_size - len(raw))


def _decode_cstr(
    name: str, raw: bytes, min_len: int, max_len: int
) -> str:
    nul = raw.find(b"\x00")
    if nul < 0:
        raise ConfigError(f"{name} is not NUL-terminated")
    if nul < min_len or nul > max_len:
        raise ConfigError(
            f"{name} byte length must be {min_len}..{max_len}, got {nul}"
        )
    try:
        return raw[:nul].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError(f"{name} is not valid UTF-8: {exc}") from exc


def validate_config(raw_cfg: dict[str, Any]) -> dict[str, Any]:
    unknown = set(raw_cfg.keys()) - KNOWN_KEYS
    if unknown:
        raise ConfigError(
            f"Unknown config key(s): {', '.join(sorted(unknown))}"
        )

    cfg = dict(DEFAULTS)
    for k, v in raw_cfg.items():
        if v is not None:
            cfg[k] = v

    if cfg["wifi_ssid"] is None:
        raise ConfigError("wifi_ssid is required")
    wifi_auth = parse_auth_mode(cfg["wifi_auth"])

    if cfg["wifi_password"] is None:
        if wifi_auth == AUTH_MODES["OPEN"]:
            wifi_password = ""
        else:
            raise ConfigError("wifi_password is required unless wifi_auth is OPEN")
    else:
        wifi_password = cfg["wifi_password"]

    min_pw_len = 0 if wifi_auth == AUTH_MODES["OPEN"] else 1

    # Validate encodings/lengths
    _encode_cstr("wifi_ssid", cfg["wifi_ssid"], SSID_BUF_SIZE, 1, SSID_MAX_LEN)
    _encode_cstr(
        "wifi_password",
        wifi_password,
        PASSWORD_BUF_SIZE,
        min_pw_len,
        PASSWORD_MAX_LEN,
    )
    _encode_cstr(
        "ntp_server",
        cfg["ntp_server"],
        NTP_SERVER_BUF_SIZE,
        1,
        NTP_SERVER_MAX_LEN,
    )

    ntp_port = _require_int("ntp_port", cfg["ntp_port"], 1, 65535)
    timezone_offset_s = _require_int(
        "timezone_offset_s",
        cfg["timezone_offset_s"],
        MIN_TZ_OFFSET_S,
        MAX_TZ_OFFSET_S,
    )
    ntp_resync_minutes = _require_int(
        "ntp_resync_minutes", cfg["ntp_resync_minutes"], 1, MAX_RESYNC_MINUTES
    )
    ntp_resync_retry_minutes = _require_int(
        "ntp_resync_retry_minutes",
        cfg["ntp_resync_retry_minutes"],
        1,
        MAX_RESYNC_MINUTES,
    )
    full_refresh_min = _require_int(
        "full_refresh_interval_minutes",
        cfg["full_refresh_interval_minutes"],
        1,
        60,
    )
    if full_refresh_min not in VALID_FULL_REFRESH_VALUES:
        raise ConfigError(
            "full_refresh_interval_minutes must be a positive divisor of 60 "
            f"({sorted(VALID_FULL_REFRESH_VALUES)}), got {full_refresh_min}"
        )
    epd_rotate = cfg["epd_rotate_180"]
    if not isinstance(epd_rotate, bool):
        raise ConfigError(
            f"epd_rotate_180 must be a boolean, got {epd_rotate!r}"
        )

    return {
        "wifi_ssid": cfg["wifi_ssid"],
        "wifi_password": wifi_password,
        "wifi_auth": wifi_auth,
        "ntp_server": cfg["ntp_server"],
        "ntp_port": ntp_port,
        "timezone_offset_s": timezone_offset_s,
        "ntp_resync_minutes": ntp_resync_minutes,
        "ntp_resync_retry_minutes": ntp_resync_retry_minutes,
        "full_refresh_interval_minutes": full_refresh_min,
        "epd_rotate_180": epd_rotate,
    }


def crc32_ieee(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def pack_config_blob(raw_cfg: dict[str, Any]) -> bytes:
    cfg = validate_config(raw_cfg)
    min_pw_len = 0 if cfg["wifi_auth"] == AUTH_MODES["OPEN"] else 1
    ssid_bytes = _encode_cstr(
        "wifi_ssid", cfg["wifi_ssid"], SSID_BUF_SIZE, 1, SSID_MAX_LEN
    )
    pw_bytes = _encode_cstr(
        "wifi_password",
        cfg["wifi_password"],
        PASSWORD_BUF_SIZE,
        min_pw_len,
        PASSWORD_MAX_LEN,
    )
    ntp_bytes = _encode_cstr(
        "ntp_server",
        cfg["ntp_server"],
        NTP_SERVER_BUF_SIZE,
        1,
        NTP_SERVER_MAX_LEN,
    )

    prelim = BLOB_STRUCT.pack(
        CONFIG_MAGIC,
        CONFIG_VERSION,
        BLOB_STRUCT.size,
        0,
        cfg["wifi_auth"],
        cfg["timezone_offset_s"],
        cfg["ntp_resync_minutes"],
        cfg["ntp_resync_retry_minutes"],
        cfg["ntp_port"],
        cfg["full_refresh_interval_minutes"],
        1 if cfg["epd_rotate_180"] else 0,
        b"\x00\x00\x00",
        ssid_bytes,
        pw_bytes,
        ntp_bytes,
    )
    crc = crc32_ieee(prelim[PAYLOAD_OFFSET:])
    return prelim[:12] + struct.pack("<I", crc) + prelim[PAYLOAD_OFFSET:]


def unpack_config_blob(blob: bytes) -> dict[str, Any]:
    if len(blob) != BLOB_STRUCT.size:
        raise ConfigError(
            f"Config blob must be {BLOB_STRUCT.size} bytes, got {len(blob)}"
        )
    (
        magic,
        version,
        struct_size,
        stored_crc,
        wifi_auth,
        timezone_offset_s,
        ntp_resync_minutes,
        ntp_resync_retry_minutes,
        ntp_port,
        full_refresh_min,
        epd_rotate_180,
        reserved,
        ssid_raw,
        pw_raw,
        ntp_raw,
    ) = BLOB_STRUCT.unpack(blob)

    if magic != CONFIG_MAGIC:
        raise ConfigError(f"Invalid magic: {magic!r} (expected {CONFIG_MAGIC!r})")
    if version != CONFIG_VERSION:
        raise ConfigError(
            f"Unsupported config version: {version} (expected {CONFIG_VERSION})"
        )
    if struct_size != BLOB_STRUCT.size:
        raise ConfigError(
            f"Invalid struct_size: {struct_size} (expected {BLOB_STRUCT.size})"
        )

    expected_crc = crc32_ieee(blob[PAYLOAD_OFFSET:])
    if stored_crc != expected_crc:
        raise ConfigError(
            f"CRC-32 mismatch: stored=0x{stored_crc:08X} "
            f"expected=0x{expected_crc:08X}"
        )

    if reserved != b"\x00\x00\x00":
        raise ConfigError(f"Reserved bytes must be zero, got {reserved.hex()}")
    if wifi_auth not in AUTH_VALUE_TO_NAME:
        raise ConfigError(f"Unsupported wifi_auth: 0x{wifi_auth:08X}")
    if epd_rotate_180 not in (0, 1):
        raise ConfigError(f"Invalid epd_rotate_180 byte: {epd_rotate_180}")

    min_pw_len = 0 if wifi_auth == AUTH_MODES["OPEN"] else 1
    decoded = {
        "wifi_ssid": _decode_cstr("wifi_ssid", ssid_raw, 1, SSID_MAX_LEN),
        "wifi_password": _decode_cstr(
            "wifi_password", pw_raw, min_pw_len, PASSWORD_MAX_LEN
        ),
        "wifi_auth": wifi_auth,
        "ntp_server": _decode_cstr(
            "ntp_server", ntp_raw, 1, NTP_SERVER_MAX_LEN
        ),
        "ntp_port": ntp_port,
        "timezone_offset_s": timezone_offset_s,
        "ntp_resync_minutes": ntp_resync_minutes,
        "ntp_resync_retry_minutes": ntp_resync_retry_minutes,
        "full_refresh_interval_minutes": full_refresh_min,
        "epd_rotate_180": epd_rotate_180 == 1,
    }
    return validate_config(decoded)


def make_uf2_block(
    target_addr: int, payload: bytes, block_no: int, num_blocks: int
) -> bytes:
    if len(payload) > UF2_PAYLOAD_MAX:
        raise ConfigError(f"UF2 payload too large: {len(payload)}")
    header = UF2_HEADER_STRUCT.pack(
        UF2_MAGIC_START0,
        UF2_MAGIC_START1,
        UF2_FLAG_FAMILY_ID_PRESENT,
        target_addr,
        len(payload),
        block_no,
        num_blocks,
        RP2040_FAMILY_ID,
    )
    data = payload + b"\x00" * (UF2_PAYLOAD_MAX - len(payload))
    return header + data + struct.pack("<I", UF2_MAGIC_END)


def parse_uf2_blocks(raw: bytes) -> list[dict[str, Any]]:
    if len(raw) == 0 or (len(raw) % UF2_BLOCK_SIZE) != 0:
        raise ConfigError(
            f"UF2 size must be a positive multiple of {UF2_BLOCK_SIZE} bytes, "
            f"got {len(raw)}"
        )
    blocks: list[dict[str, Any]] = []
    for i in range(0, len(raw), UF2_BLOCK_SIZE):
        blk = raw[i : i + UF2_BLOCK_SIZE]
        (
            magic0,
            magic1,
            flags,
            target_addr,
            payload_size,
            block_no,
            num_blocks,
            family_id,
        ) = UF2_HEADER_STRUCT.unpack_from(blk, 0)
        magic_end = struct.unpack_from("<I", blk, UF2_BLOCK_SIZE - 4)[0]
        if (
            magic0 != UF2_MAGIC_START0
            or magic1 != UF2_MAGIC_START1
            or magic_end != UF2_MAGIC_END
        ):
            raise ConfigError(
                f"Invalid UF2 magic in block {i // UF2_BLOCK_SIZE}"
            )
        if not (flags & UF2_FLAG_FAMILY_ID_PRESENT):
            raise ConfigError(
                f"Block {i // UF2_BLOCK_SIZE} is missing family ID flag"
            )
        if family_id != RP2040_FAMILY_ID:
            raise ConfigError(
                f"Block {i // UF2_BLOCK_SIZE} has unexpected family ID "
                f"0x{family_id:08X} (expected 0x{RP2040_FAMILY_ID:08X})"
            )
        if payload_size > UF2_PAYLOAD_MAX:
            raise ConfigError(
                f"Block {i // UF2_BLOCK_SIZE} has invalid payload size "
                f"{payload_size}"
            )
        blocks.append(
            {
                "raw": blk,
                "target_addr": target_addr,
                "payload_size": payload_size,
                "block_no": block_no,
                "num_blocks": num_blocks,
                "payload": blk[32 : 32 + payload_size],
            }
        )
    return blocks


def renumber_uf2_blocks(raw_blocks: list[bytes]) -> bytes:
    total = len(raw_blocks)
    out = bytearray()
    for idx, blk in enumerate(raw_blocks):
        patched = bytearray(blk)
        struct.pack_into("<II", patched, 20, idx, total)
        out.extend(patched)
    return bytes(out)


def build_config_sector_uf2_blocks(blob: bytes | None) -> list[bytes]:
    if blob is None:
        sector = b"\xff" * FLASH_SECTOR_SIZE
    else:
        if len(blob) != BLOB_STRUCT.size:
            raise ConfigError(
                f"Expected {BLOB_STRUCT.size}-byte blob, got {len(blob)}"
            )
        sector = blob + b"\xff" * (FLASH_SECTOR_SIZE - len(blob))

    blocks: list[bytes] = []
    for i in range(CONFIG_BLOCK_COUNT):
        offset = i * UF2_FLASH_PAGE_SIZE
        chunk = sector[offset : offset + UF2_FLASH_PAGE_SIZE]
        addr = CONFIG_FLASH_ADDR + offset
        blocks.append(make_uf2_block(addr, chunk, i, CONFIG_BLOCK_COUNT))
    return blocks


def build_uf2_bytes(
    blob: bytes | None, merge_path: Path | None = None
) -> bytes:
    cfg_blocks = build_config_sector_uf2_blocks(blob)
    if merge_path is None:
        return b"".join(cfg_blocks)

    fw_raw = merge_path.read_bytes()
    fw_blocks = parse_uf2_blocks(fw_raw)
    for idx, blk in enumerate(fw_blocks):
        start = blk["target_addr"]
        end = start + blk["payload_size"]
        if start < CONFIG_FLASH_END and end > CONFIG_FLASH_ADDR:
            raise ConfigError(
                f"Firmware block {idx} (0x{start:08X}..0x{end:08X}) overlaps "
                f"config sector (0x{CONFIG_FLASH_ADDR:08X}..0x{CONFIG_FLASH_END:08X})"
            )

    all_blocks = [blk["raw"] for blk in fw_blocks] + cfg_blocks
    return renumber_uf2_blocks(all_blocks)


def inspect_uf2(path: Path, show_password: bool = False) -> str:
    blocks = parse_uf2_blocks(path.read_bytes())
    target_block = None
    for blk in blocks:
        if blk["target_addr"] == CONFIG_FLASH_ADDR:
            target_block = blk
            break
    if target_block is None:
        raise ConfigError(
            f"No config block at 0x{CONFIG_FLASH_ADDR:08X} found in {path}"
        )

    payload = target_block["payload"]
    if len(payload) < BLOB_STRUCT.size:
        raise ConfigError(
            f"Config block payload at 0x{CONFIG_FLASH_ADDR:08X} is too short "
            f"({len(payload)} bytes)"
        )
    blob = payload[: BLOB_STRUCT.size]
    if blob == b"\xff" * BLOB_STRUCT.size:
        return (
            f"File: {path} ({len(blocks)} UF2 blocks)\n"
            f"Config sector (0x{CONFIG_FLASH_ADDR:08X}): "
            "ERASED (all 0xFF; device will use compile-time defaults)"
        )

    cfg = unpack_config_blob(blob)
    auth_name = AUTH_VALUE_TO_NAME[cfg["wifi_auth"]]
    password_display = (
        cfg["wifi_password"]
        if show_password
        else ("*" * len(cfg["wifi_password"]) if cfg["wifi_password"] else "(empty)")
    )
    crc = struct.unpack_from("<I", blob, 12)[0]
    lines = [
        f"File: {path} ({len(blocks)} UF2 blocks)",
        f"Config sector (0x{CONFIG_FLASH_ADDR:08X}): VALID (v{CONFIG_VERSION}, CRC32=0x{crc:08X})",
        f"  wifi_ssid:                     {cfg['wifi_ssid']}",
        f"  wifi_password:                 {password_display}",
        f"  wifi_auth:                     {auth_name} (0x{cfg['wifi_auth']:08X})",
        f"  ntp_server:                    {cfg['ntp_server']}",
        f"  ntp_port:                      {cfg['ntp_port']}",
        f"  timezone_offset_s:             {cfg['timezone_offset_s']}",
        f"  ntp_resync_minutes:            {cfg['ntp_resync_minutes']}",
        f"  ntp_resync_retry_minutes:      {cfg['ntp_resync_retry_minutes']}",
        f"  full_refresh_interval_minutes: {cfg['full_refresh_interval_minutes']}",
        f"  epd_rotate_180:                {cfg['epd_rotate_180']}",
    ]
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate, merge, clear, or inspect PicoClock runtime config UF2 "
            "files for the last 4 KB Flash sector (0x101FF000)."
        )
    )
    parser.add_argument(
        "--inspect",
        metavar="UF2",
        type=Path,
        help="Inspect and validate config sector inside an existing UF2 file",
    )
    parser.add_argument(
        "--show-password",
        action="store_true",
        help="Show plaintext Wi-Fi password when using --inspect",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Generate an erased (all 0xFF) config sector UF2 to restore defaults",
    )
    parser.add_argument(
        "--config",
        metavar="JSON",
        type=Path,
        help="Path to JSON configuration file",
    )
    parser.add_argument(
        "--merge",
        metavar="FIRMWARE_UF2",
        type=Path,
        help="Merge config sector with an existing firmware UF2 file",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUT_UF2",
        type=Path,
        default=Path("config.uf2"),
        help="Output UF2 path (default: config.uf2)",
    )

    cfg_group = parser.add_argument_group("configuration overrides")
    cfg_group.add_argument("--ssid", dest="wifi_ssid", help="Wi-Fi SSID")
    cfg_group.add_argument(
        "--password", dest="wifi_password", help="Wi-Fi password"
    )
    cfg_group.add_argument(
        "--auth",
        dest="wifi_auth",
        help="Wi-Fi auth mode (OPEN, WPA_TKIP_PSK, WPA2_AES_PSK, WPA2_MIXED_PSK, WPA3_SAE_AES_PSK, WPA3_WPA2_AES_PSK)",
    )
    cfg_group.add_argument(
        "--ntp-server", dest="ntp_server", help="NTP server hostname or IP"
    )
    cfg_group.add_argument(
        "--ntp-port", dest="ntp_port", type=int, help="NTP UDP port (1..65535)"
    )
    cfg_group.add_argument(
        "--tz-offset",
        dest="timezone_offset_s",
        type=int,
        help="Timezone offset in seconds (-43200..50400, e.g. 32400 for JST)",
    )
    cfg_group.add_argument(
        "--resync-min",
        dest="ntp_resync_minutes",
        type=int,
        help="NTP resync interval in minutes",
    )
    cfg_group.add_argument(
        "--retry-min",
        dest="ntp_resync_retry_minutes",
        type=int,
        help="NTP retry interval on failure in minutes",
    )
    cfg_group.add_argument(
        "--full-refresh-min",
        dest="full_refresh_interval_minutes",
        type=int,
        help="Full e-Paper refresh interval in minutes (divisor of 60)",
    )
    cfg_group.add_argument(
        "--rotate-180",
        dest="epd_rotate_180",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Rotate display output by 180 degrees",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        if args.inspect is not None:
            print(inspect_uf2(args.inspect, show_password=args.show_password))
            return 0

        override_values = {
            k: getattr(args, k)
            for k in KNOWN_KEYS
            if getattr(args, k) is not None
        }

        if args.clear:
            if args.config is not None or override_values:
                raise ConfigError(
                    "--clear cannot be combined with --config or config override options"
                )
            uf2_bytes = build_uf2_bytes(None, merge_path=args.merge)
            args.output.write_bytes(uf2_bytes)
            print(
                f"Wrote cleared config UF2 to {args.output} "
                f"({len(uf2_bytes)} bytes, {len(uf2_bytes) // UF2_BLOCK_SIZE} blocks)"
            )
            return 0

        merged_cfg: dict[str, Any] = {}
        if args.config is not None:
            try:
                loaded = json.loads(args.config.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ConfigError(f"Failed to parse {args.config}: {exc}") from exc
            if not isinstance(loaded, dict):
                raise ConfigError(
                    f"Config JSON root must be an object in {args.config}"
                )
            merged_cfg.update(loaded)

        merged_cfg.update(override_values)
        blob = pack_config_blob(merged_cfg)
        uf2_bytes = build_uf2_bytes(blob, merge_path=args.merge)
        args.output.write_bytes(uf2_bytes)
        print(
            f"Wrote config UF2 to {args.output} "
            f"({len(uf2_bytes)} bytes, {len(uf2_bytes) // UF2_BLOCK_SIZE} blocks)"
        )
        return 0
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"I/O Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
