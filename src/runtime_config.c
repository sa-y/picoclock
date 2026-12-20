#include "runtime_config.h"
#include "app_config.h"

#include "hardware/regs/addressmap.h"
#include "pico/cyw43_arch.h"
#include "pico/stdlib.h"
#include <stddef.h>
#include <stdio.h>
#include <string.h>

_Static_assert(PICO_FLASH_SIZE_BYTES >= RUNTIME_CONFIG_SECTOR_SIZE,
               "PICO_FLASH_SIZE_BYTES must be at least one config sector");

#define CONFIG_FLASH_ADDR                                                      \
  ((uintptr_t)XIP_BASE + (uintptr_t)PICO_FLASH_SIZE_BYTES -                    \
   (uintptr_t)RUNTIME_CONFIG_SECTOR_SIZE)

extern const uint8_t __flash_binary_end[];

static runtime_config_t s_config;
static bool s_initialized = false;
static bool s_loaded_from_flash = false;

static bool is_valid_wifi_auth(uint32_t auth) {
  switch (auth) {
  case CYW43_AUTH_OPEN:
  case CYW43_AUTH_WPA_TKIP_PSK:
  case CYW43_AUTH_WPA2_AES_PSK:
  case CYW43_AUTH_WPA2_MIXED_PSK:
  case CYW43_AUTH_WPA3_SAE_AES_PSK:
  case CYW43_AUTH_WPA3_WPA2_AES_PSK:
    return true;
  default:
    return false;
  }
}

static bool validate_cstr(const char *buf, size_t buf_size, size_t min_len,
                          size_t max_len) {
  const void *nul = memchr(buf, '\0', buf_size);
  if (nul == NULL) {
    return false;
  }
  size_t len = (size_t)((const char *)nul - buf);
  return len >= min_len && len <= max_len;
}

static void runtime_config_load_defaults(runtime_config_t *cfg) {
  memset(cfg, 0, sizeof(*cfg));
  snprintf(cfg->wifi_ssid, sizeof(cfg->wifi_ssid), "%s", WIFI_SSID);
  snprintf(cfg->wifi_password, sizeof(cfg->wifi_password), "%s", WIFI_PASSWORD);
  cfg->wifi_auth = (uint32_t)WIFI_AUTH;
  snprintf(cfg->ntp_server, sizeof(cfg->ntp_server), "%s", NTP_SERVER);
  cfg->ntp_port = (uint16_t)NTP_PORT;
  cfg->timezone_offset_s = (int32_t)TIMEZONE_OFFSET_S;
  cfg->ntp_resync_minutes = (uint32_t)NTP_RESYNC_MINUTES;
  cfg->ntp_resync_retry_minutes = (uint32_t)NTP_RESYNC_RETRY_MINUTES;
  cfg->full_refresh_interval_minutes = (uint16_t)FULL_REFRESH_INTERVAL_MINUTES;
  cfg->epd_rotate_180 = (EPD_ROTATE_180 != 0);
}

uint32_t runtime_config_crc32(const void *data, size_t len) {
  const uint8_t *bytes = (const uint8_t *)data;
  uint32_t crc = 0xFFFFFFFFu;
  for (size_t i = 0; i < len; i++) {
    crc ^= (uint32_t)bytes[i];
    for (int bit = 0; bit < 8; bit++) {
      if (crc & 1u) {
        crc = (crc >> 1) ^ 0xEDB88320u;
      } else {
        crc >>= 1;
      }
    }
  }
  return crc ^ 0xFFFFFFFFu;
}

bool runtime_config_parse_blob(const runtime_config_blob_t *blob,
                               runtime_config_t *out_cfg) {
  if (blob == NULL || out_cfg == NULL) {
    return false;
  }

  if (memcmp(blob->magic, RUNTIME_CONFIG_MAGIC, RUNTIME_CONFIG_MAGIC_LEN) !=
      0) {
    return false;
  }
  if (blob->version != RUNTIME_CONFIG_VERSION ||
      blob->struct_size != sizeof(runtime_config_blob_t)) {
    return false;
  }

  const size_t payload_offset = offsetof(runtime_config_blob_t, wifi_auth);
  const size_t payload_len = sizeof(runtime_config_blob_t) - payload_offset;
  const uint32_t expected_crc =
      runtime_config_crc32((const uint8_t *)blob + payload_offset, payload_len);
  if (blob->crc32 != expected_crc) {
    return false;
  }

  if (!is_valid_wifi_auth(blob->wifi_auth)) {
    return false;
  }
  if (blob->reserved[0] != 0 || blob->reserved[1] != 0 ||
      blob->reserved[2] != 0) {
    return false;
  }

  const size_t min_password_len =
      (blob->wifi_auth == CYW43_AUTH_OPEN) ? 0u : 1u;
  if (!validate_cstr(blob->wifi_ssid, sizeof(blob->wifi_ssid), 1u,
                     RUNTIME_CONFIG_SSID_MAX_LEN) ||
      !validate_cstr(blob->wifi_password, sizeof(blob->wifi_password),
                     min_password_len, RUNTIME_CONFIG_PASSWORD_MAX_LEN) ||
      !validate_cstr(blob->ntp_server, sizeof(blob->ntp_server), 1u,
                     RUNTIME_CONFIG_NTP_SERVER_MAX_LEN)) {
    return false;
  }

  if (blob->ntp_port < 1u) {
    return false;
  }
  if (blob->timezone_offset_s < RUNTIME_CONFIG_MIN_TZ_OFFSET_S ||
      blob->timezone_offset_s > RUNTIME_CONFIG_MAX_TZ_OFFSET_S) {
    return false;
  }
  if (blob->ntp_resync_minutes < 1u ||
      blob->ntp_resync_minutes > RUNTIME_CONFIG_MAX_RESYNC_MINUTES) {
    return false;
  }
  if (blob->ntp_resync_retry_minutes < 1u ||
      blob->ntp_resync_retry_minutes > RUNTIME_CONFIG_MAX_RESYNC_MINUTES) {
    return false;
  }
  if (blob->full_refresh_interval_min == 0u ||
      (60u % blob->full_refresh_interval_min) != 0u) {
    return false;
  }
  if (blob->epd_rotate_180 > 1u) {
    return false;
  }

  memset(out_cfg, 0, sizeof(*out_cfg));
  memcpy(out_cfg->wifi_ssid, blob->wifi_ssid, sizeof(out_cfg->wifi_ssid));
  memcpy(out_cfg->wifi_password, blob->wifi_password,
         sizeof(out_cfg->wifi_password));
  out_cfg->wifi_auth = blob->wifi_auth;
  memcpy(out_cfg->ntp_server, blob->ntp_server, sizeof(out_cfg->ntp_server));
  out_cfg->ntp_port = blob->ntp_port;
  out_cfg->timezone_offset_s = blob->timezone_offset_s;
  out_cfg->ntp_resync_minutes = blob->ntp_resync_minutes;
  out_cfg->ntp_resync_retry_minutes = blob->ntp_resync_retry_minutes;
  out_cfg->full_refresh_interval_minutes = blob->full_refresh_interval_min;
  out_cfg->epd_rotate_180 = (blob->epd_rotate_180 != 0u);
  return true;
}

void runtime_config_init(void) {
  runtime_config_load_defaults(&s_config);
  s_loaded_from_flash = false;
  s_initialized = true;

  const uintptr_t flash_end = (uintptr_t)__flash_binary_end;
  if (flash_end <= CONFIG_FLASH_ADDR) {
    runtime_config_blob_t blob;
    memcpy(&blob, (const void *)CONFIG_FLASH_ADDR, sizeof(blob));

    runtime_config_t parsed;
    if (runtime_config_parse_blob(&blob, &parsed)) {
      s_config = parsed;
      s_loaded_from_flash = true;
    }
  }

#if LIB_PICO_STDIO_UART || LIB_PICO_STDIO_USB
  if (s_loaded_from_flash) {
    printf("config: loaded from Flash (0x%08lx): ssid=\"%s\" auth=0x%08lx "
           "ntp=\"%s:%u\" tz=%ld resync=%lu retry=%lu full_refresh=%u "
           "rotate_180=%d\n",
           (unsigned long)CONFIG_FLASH_ADDR, s_config.wifi_ssid,
           (unsigned long)s_config.wifi_auth, s_config.ntp_server,
           (unsigned)s_config.ntp_port, (long)s_config.timezone_offset_s,
           (unsigned long)s_config.ntp_resync_minutes,
           (unsigned long)s_config.ntp_resync_retry_minutes,
           (unsigned)s_config.full_refresh_interval_minutes,
           s_config.epd_rotate_180 ? 1 : 0);
  } else if (flash_end > CONFIG_FLASH_ADDR) {
    printf("config: firmware overlaps config sector (0x%08lx > 0x%08lx), "
           "using defaults\n",
           (unsigned long)flash_end, (unsigned long)CONFIG_FLASH_ADDR);
  } else {
    printf("config: no valid Flash config at 0x%08lx, using compile-time "
           "defaults\n",
           (unsigned long)CONFIG_FLASH_ADDR);
  }
#endif
}

const runtime_config_t *runtime_config_get(void) {
  if (!s_initialized) {
    runtime_config_init();
  }
  return &s_config;
}

bool runtime_config_is_from_flash(void) { return s_loaded_from_flash; }
