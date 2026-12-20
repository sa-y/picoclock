#ifndef RUNTIME_CONFIG_H
#define RUNTIME_CONFIG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define RUNTIME_CONFIG_MAGIC "PICOCFG1"
#define RUNTIME_CONFIG_MAGIC_LEN 8u
#define RUNTIME_CONFIG_VERSION 1u
#define RUNTIME_CONFIG_SECTOR_SIZE 4096u

#define RUNTIME_CONFIG_SSID_BUF_SIZE 36u
#define RUNTIME_CONFIG_SSID_MAX_LEN 32u
#define RUNTIME_CONFIG_PASSWORD_BUF_SIZE 68u
#define RUNTIME_CONFIG_PASSWORD_MAX_LEN 64u
#define RUNTIME_CONFIG_NTP_SERVER_BUF_SIZE 112u
#define RUNTIME_CONFIG_NTP_SERVER_MAX_LEN 111u

#define RUNTIME_CONFIG_MAX_RESYNC_MINUTES 525600u
#define RUNTIME_CONFIG_MIN_TZ_OFFSET_S (-43200)
#define RUNTIME_CONFIG_MAX_TZ_OFFSET_S 50400

// Binary layout stored at the start of the last 4 KB Flash sector (0x101FF000
// on 2 MB Pico W). Little-endian, naturally aligned, exactly 256 bytes.
typedef struct {
  uint8_t magic[RUNTIME_CONFIG_MAGIC_LEN];                   // offset   0
  uint16_t version;                                          // offset   8
  uint16_t struct_size;                                      // offset  10 (256)
  uint32_t crc32;                                            // offset  12 (IEEE CRC-32 of bytes 16..255)
  uint32_t wifi_auth;                                        // offset  16
  int32_t timezone_offset_s;                                 // offset  20
  uint32_t ntp_resync_minutes;                               // offset  24
  uint32_t ntp_resync_retry_minutes;                         // offset  28
  uint16_t ntp_port;                                         // offset  32
  uint16_t full_refresh_interval_min;                        // offset  34
  uint8_t epd_rotate_180;                                    // offset  36
  uint8_t reserved[3];                                       // offset  37 (must be 0)
  char wifi_ssid[RUNTIME_CONFIG_SSID_BUF_SIZE];              // offset  40
  char wifi_password[RUNTIME_CONFIG_PASSWORD_BUF_SIZE];      // offset  76
  char ntp_server[RUNTIME_CONFIG_NTP_SERVER_BUF_SIZE];       // offset 144
} runtime_config_blob_t;

_Static_assert(sizeof(runtime_config_blob_t) == 256u,
               "runtime_config_blob_t must be exactly 256 bytes");
_Static_assert(offsetof(runtime_config_blob_t, version) == 8u,
               "version offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, struct_size) == 10u,
               "struct_size offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, crc32) == 12u,
               "crc32 offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, wifi_auth) == 16u,
               "wifi_auth offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, timezone_offset_s) == 20u,
               "timezone_offset_s offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, ntp_resync_minutes) == 24u,
               "ntp_resync_minutes offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, ntp_resync_retry_minutes) == 28u,
               "ntp_resync_retry_minutes offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, ntp_port) == 32u,
               "ntp_port offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, full_refresh_interval_min) == 34u,
               "full_refresh_interval_min offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, epd_rotate_180) == 36u,
               "epd_rotate_180 offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, reserved) == 37u,
               "reserved offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, wifi_ssid) == 40u,
               "wifi_ssid offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, wifi_password) == 76u,
               "wifi_password offset mismatch");
_Static_assert(offsetof(runtime_config_blob_t, ntp_server) == 144u,
               "ntp_server offset mismatch");

typedef struct {
  char wifi_ssid[RUNTIME_CONFIG_SSID_BUF_SIZE];
  char wifi_password[RUNTIME_CONFIG_PASSWORD_BUF_SIZE];
  uint32_t wifi_auth;
  char ntp_server[RUNTIME_CONFIG_NTP_SERVER_BUF_SIZE];
  uint16_t ntp_port;
  int32_t timezone_offset_s;
  uint32_t ntp_resync_minutes;
  uint32_t ntp_resync_retry_minutes;
  uint16_t full_refresh_interval_minutes;
  bool epd_rotate_180;
} runtime_config_t;

// Initialize runtime configuration from Flash if a valid blob is present,
// otherwise fall back to compile-time defaults from app_config.h.
void runtime_config_init(void);

// Return the active runtime configuration (lazily initializes defaults if
// called before runtime_config_init()).
const runtime_config_t *runtime_config_get(void);

// Return true if the active configuration was loaded from Flash.
bool runtime_config_is_from_flash(void);

// Compute standard IEEE 802.3 CRC-32 matching Python's zlib.crc32().
uint32_t runtime_config_crc32(const void *data, size_t len);

// Validate and decode a Flash configuration blob into out_cfg.
bool runtime_config_parse_blob(const runtime_config_blob_t *blob,
                               runtime_config_t *out_cfg);

#endif // RUNTIME_CONFIG_H
