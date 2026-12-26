/* Bring-up only. Both app slots report their identity without driving a peripheral. */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "sdkconfig.h"
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_ota_ops.h"
#include "esp_sleep.h"
#include "esp_system.h"
#include "soc/soc_caps.h"
#include "soc/sdmmc_pins.h"
#include "driver/parlio_rx.h"
#include "driver/parlio_tx.h"
#include "board_pins.h"

#ifndef CONFIG_IDF_TARGET_ESP32S31
#error "An ESP32-S31 is required"
#endif

_Static_assert(SOC_HP_I2C_NUM >= 2 && SOC_I2S_SUPPORTED, "separate buses required");
_Static_assert(SOC_USB_OTG_SUPPORTED && SOC_USB_UTMI_PHY_NUM == 1, "USB HS PHY");
_Static_assert(SOC_PM_SUPPORT_EXT1_WAKEUP && JK_MAIN_OK_WAKE < SOC_RTCIO_PIN_COUNT,
               "wake must be on an LP GPIO");
_Static_assert(CONFIG_BOOTLOADER_NUM_PIN_APP_TEST == JK_DIP_PROG_N, "DIP GPIO mismatch");
_Static_assert(SOC_SDMMC_DATA_WIDTH_MAX >= 4, "4-bit TF");
_Static_assert(JK_TF_CLK == SDMMC_SLOT0_IOMUX_PIN_NUM_CLK &&
               JK_TF_CMD == SDMMC_SLOT0_IOMUX_PIN_NUM_CMD &&
               JK_TF_D0 == SDMMC_SLOT0_IOMUX_PIN_NUM_D0 &&
               JK_TF_D1 == SDMMC_SLOT0_IOMUX_PIN_NUM_D1 &&
               JK_TF_D2 == SDMMC_SLOT0_IOMUX_PIN_NUM_D2 &&
               JK_TF_D3 == SDMMC_SLOT0_IOMUX_PIN_NUM_D3, "SDMMC pin conflict");
_Static_assert(PARLIO_RX_UNIT_MAX_DATA_WIDTH > 8 && PARLIO_TX_UNIT_MAX_DATA_WIDTH >= 8,
               "8 bits and an RX delimiter lane required");

#if CONFIG_JK_PARLIO_ECHO
esp_err_t jk_parlio_echo(void);
#endif

void app_main(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    const esp_partition_t *running = esp_ota_get_running_partition();
    uint32_t bytes = 0;
    ESP_ERROR_CHECK(esp_flash_get_physical_size(NULL, &bytes));
    printf("JK S31 diagnostic %s | %s IDF %s | rev %u | %u cores\n",
           JK_DIAGNOSTIC_NAME, CONFIG_IDF_TARGET, esp_get_idf_version(),
           (unsigned)chip.revision, (unsigned)chip.cores);
    printf("partition=%s offset=0x%" PRIx32 " flash=%" PRIu32
           " reset=%d wake=0x%" PRIx32 "\n", running->label, running->address,
           bytes, (int)esp_reset_reason(), esp_sleep_get_wakeup_causes());
    if (chip.model != CHIP_ESP32S31 || bytes != 16U * 1024U * 1024U ||
        strcmp(running->label, JK_DIAGNOSTIC_NAME) != 0) {
        puts("FAIL: target, flash size or slot mismatch");
        return;
    }
    puts("PASS: target, flash size and slot only.");
#if CONFIG_JK_PARLIO_ECHO
    const esp_err_t result = jk_parlio_echo();
    printf("PARLIO echo: %s\n", esp_err_to_name(result));
#endif
}
