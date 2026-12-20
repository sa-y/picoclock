"""Unit tests for tools/make_config_uf2.py."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_config_uf2 as tool  # noqa: E402


SAMPLE_CONFIG = {
    "wifi_ssid": "TestNetwork",
    "wifi_password": "secret-password-123",
    "wifi_auth": "WPA2_AES_PSK",
    "ntp_server": "ntp.nict.jp",
    "ntp_port": 123,
    "timezone_offset_s": 32400,
    "ntp_resync_minutes": 360,
    "ntp_resync_retry_minutes": 15,
    "full_refresh_interval_minutes": 30,
    "epd_rotate_180": True,
}


class TestMakeConfigUf2(unittest.TestCase):
    def test_blob_layout_and_round_trip(self) -> None:
        blob = tool.pack_config_blob(SAMPLE_CONFIG)
        self.assertEqual(len(blob), 256)
        self.assertEqual(blob[0:8], b"PICOCFG1")
        self.assertEqual(struct.unpack_from("<HH", blob, 8), (1, 256))
        stored_crc = struct.unpack_from("<I", blob, 12)[0]
        self.assertEqual(stored_crc, tool.crc32_ieee(blob[16:]))
        self.assertEqual(struct.unpack_from("<I", blob, 16)[0], 0x00400004)
        self.assertEqual(struct.unpack_from("<i", blob, 20)[0], 32400)
        self.assertEqual(struct.unpack_from("<II", blob, 24), (360, 15))
        self.assertEqual(struct.unpack_from("<HH", blob, 32), (123, 30))
        self.assertEqual(blob[36], 1)
        self.assertEqual(blob[37:40], b"\x00\x00\x00")
        self.assertTrue(blob[40:76].startswith(b"TestNetwork\x00"))
        self.assertTrue(blob[76:144].startswith(b"secret-password-123\x00"))
        self.assertTrue(blob[144:256].startswith(b"ntp.nict.jp\x00"))

        decoded = tool.unpack_config_blob(blob)
        self.assertEqual(decoded["wifi_ssid"], "TestNetwork")
        self.assertEqual(decoded["wifi_password"], "secret-password-123")
        self.assertEqual(decoded["wifi_auth"], 0x00400004)
        self.assertEqual(decoded["ntp_server"], "ntp.nict.jp")
        self.assertEqual(decoded["ntp_port"], 123)
        self.assertEqual(decoded["timezone_offset_s"], 32400)
        self.assertEqual(decoded["ntp_resync_minutes"], 360)
        self.assertEqual(decoded["ntp_resync_retry_minutes"], 15)
        self.assertEqual(decoded["full_refresh_interval_minutes"], 30)
        self.assertTrue(decoded["epd_rotate_180"])

    def test_standalone_uf2_structure(self) -> None:
        blob = tool.pack_config_blob(SAMPLE_CONFIG)
        uf2 = tool.build_uf2_bytes(blob)
        self.assertEqual(len(uf2), 16 * 512)

        blocks = tool.parse_uf2_blocks(uf2)
        self.assertEqual(len(blocks), 16)
        for idx, blk in enumerate(blocks):
            self.assertEqual(blk["target_addr"], 0x101FF000 + idx * 256)
            self.assertEqual(blk["payload_size"], 256)
            self.assertEqual(blk["block_no"], idx)
            self.assertEqual(blk["num_blocks"], 16)
            if idx == 0:
                self.assertEqual(blk["payload"], blob)
            else:
                self.assertEqual(blk["payload"], b"\xff" * 256)

    def test_merge_and_overlap_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            fw_path = tmp_dir / "fw.uf2"
            fw_blocks = b"".join(
                [
                    tool.make_uf2_block(0x10000000, b"\xaa" * 256, 0, 2),
                    tool.make_uf2_block(0x10000100, b"\xbb" * 256, 1, 2),
                ]
            )
            fw_path.write_bytes(fw_blocks)

            blob = tool.pack_config_blob(SAMPLE_CONFIG)
            merged = tool.build_uf2_bytes(blob, merge_path=fw_path)
            blocks = tool.parse_uf2_blocks(merged)
            self.assertEqual(len(blocks), 18)
            for idx, blk in enumerate(blocks):
                self.assertEqual(blk["block_no"], idx)
                self.assertEqual(blk["num_blocks"], 18)

            merged_path = tmp_dir / "merged.uf2"
            merged_path.write_bytes(merged)
            report_masked = tool.inspect_uf2(merged_path, show_password=False)
            self.assertIn("VALID", report_masked)
            self.assertNotIn("secret-password-123", report_masked)
            report_shown = tool.inspect_uf2(merged_path, show_password=True)
            self.assertIn("secret-password-123", report_shown)

            # Overlap check
            overlap_fw = tmp_dir / "overlap.uf2"
            overlap_fw.write_bytes(
                tool.make_uf2_block(0x101FF000, b"\xcc" * 256, 0, 1)
            )
            with self.assertRaises(tool.ConfigError):
                tool.build_uf2_bytes(blob, merge_path=overlap_fw)

    def test_clear_and_inspect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clear_path = Path(tmp) / "clear.uf2"
            uf2 = tool.build_uf2_bytes(None)
            clear_path.write_bytes(uf2)
            blocks = tool.parse_uf2_blocks(uf2)
            self.assertEqual(len(blocks), 16)
            for blk in blocks:
                self.assertEqual(blk["payload"], b"\xff" * 256)
            report = tool.inspect_uf2(clear_path)
            self.assertIn("ERASED", report)

    def test_inspect_detects_corrupted_crc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad.uf2"
            blob = bytearray(tool.pack_config_blob(SAMPLE_CONFIG))
            blob[20] ^= 0x01  # Flip bit in timezone_offset_s without updating CRC
            bad_path.write_bytes(tool.build_uf2_bytes(bytes(blob)))
            with self.assertRaises(tool.ConfigError) as ctx:
                tool.inspect_uf2(bad_path)
            self.assertIn("CRC-32 mismatch", str(ctx.exception))

    def test_open_auth_allows_empty_password(self) -> None:
        cfg = {
            "wifi_ssid": "OpenCafe",
            "wifi_auth": "OPEN",
        }
        blob = tool.pack_config_blob(cfg)
        decoded = tool.unpack_config_blob(blob)
        self.assertEqual(decoded["wifi_auth"], 0x00000000)
        self.assertEqual(decoded["wifi_password"], "")

    def test_validation_errors(self) -> None:
        invalid_cases = [
            {**SAMPLE_CONFIG, "wifi_ssid": ""},
            {**SAMPLE_CONFIG, "wifi_ssid": "あ" * 11},  # 33 UTF-8 bytes
            {**SAMPLE_CONFIG, "wifi_password": ""},  # empty on WPA2
            {**SAMPLE_CONFIG, "wifi_auth": "WEP"},
            {**SAMPLE_CONFIG, "ntp_port": 0},
            {**SAMPLE_CONFIG, "ntp_port": 65536},
            {**SAMPLE_CONFIG, "timezone_offset_s": -43201},
            {**SAMPLE_CONFIG, "timezone_offset_s": 50401},
            {**SAMPLE_CONFIG, "ntp_resync_minutes": 0},
            {**SAMPLE_CONFIG, "ntp_resync_retry_minutes": 0},
            {**SAMPLE_CONFIG, "full_refresh_interval_minutes": 0},
            {**SAMPLE_CONFIG, "full_refresh_interval_minutes": 7},
            {**SAMPLE_CONFIG, "full_refresh_interval_minutes": 120},
            {**SAMPLE_CONFIG, "epd_rotate_180": 1},
            {**SAMPLE_CONFIG, "unknown_key": "value"},
        ]
        for case in invalid_cases:
            with self.subTest(case=case):
                with self.assertRaises(tool.ConfigError):
                    tool.pack_config_blob(case)

    def test_cli_config_file_and_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            cfg_json = tmp_dir / "cfg.json"
            out_uf2 = tmp_dir / "out.uf2"
            cfg_json.write_text(json.dumps(SAMPLE_CONFIG), encoding="utf-8")

            rc = tool.main(
                [
                    "--config",
                    str(cfg_json),
                    "--ssid",
                    "OverrideNet",
                    "--no-rotate-180",
                    "-o",
                    str(out_uf2),
                ]
            )
            self.assertEqual(rc, 0)
            report = tool.inspect_uf2(out_uf2)
            self.assertIn("OverrideNet", report)
            self.assertIn("epd_rotate_180:                False", report)


if __name__ == "__main__":
    unittest.main()
