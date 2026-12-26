/* One-shot electrical bring-up with fpga/rtl/parlio_echo.v only. */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#if defined(ESP_PLATFORM) || !defined(JK_ECHO_HOST_TEST)
#include "driver/gpio.h"
#include "driver/parlio_rx.h"
#include "driver/parlio_tx.h"
#include "esp_attr.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "hal/gpio_ll.h"
#include "soc/io_mux_reg.h"
#endif
#include "board_pins.h"

enum { BUS_HZ = 1000000, WAIT_MS = 5, RX_ARM_LIMIT_US = 995, QUIET_US = 10 };
#define DATA_PINS { JK_PAR_D0, JK_PAR_D1, JK_PAR_D2, JK_PAR_D3, \
                    JK_PAR_D4, JK_PAR_D5, JK_PAR_D6, JK_PAR_D7 }
_Static_assert(JK_PAR_VALID == JK_PAR_D0 + 9, "check_pins.py checks contiguous GPIO8..17");

/* DMA buffers stay valid during interrupt completion and timeout cleanup. */
static DMA_ATTR uint8_t request[32] __attribute__((aligned(64)));
static DMA_ATTR uint8_t reply[64] __attribute__((aligned(64)));
static volatile size_t received;
static volatile bool released;

/* S31-specific. Mirror the OE handling in IDF gpio_output_disable without
 * waiting for the task to run. All ten pads already use the GPIO matrix. */
static bool IRAM_ATTR tx_done(parlio_tx_unit_handle_t unit,
                              const parlio_tx_done_event_data_t *event, void *arg)
{
    gpio_dev_t *hw = GPIO_LL_GET_HW(0);
    for (int pin = JK_PAR_VALID; pin >= JK_PAR_D0; --pin) {
        gpio_ll_output_disable(hw, pin);
        gpio_ll_set_output_enable_ctrl(hw, pin, false, false);
    }
    released = true;
    return false;
}

static bool IRAM_ATTR rx_done(parlio_rx_unit_handle_t unit,
                              const parlio_rx_event_data_t *event, void *arg)
{
    received = event->recv_bytes;
    return false;
}

static esp_err_t check_input_mode(void)
{
    for (int pin = JK_PAR_D0; pin <= JK_PAR_VALID; ++pin) {
        gpio_io_config_t io;
        esp_err_t status = gpio_get_io_config(pin, &io);
        if (status != ESP_OK) {
            return status;
        }
        if (io.fun_sel != PIN_FUNC_GPIO || !io.ie || io.oe ||
            io.oe_ctrl_by_periph || io.oe_inv || io.pu || io.pd) {
            printf("PARLIO GPIO%d is not a released input\n", pin);
            return ESP_ERR_INVALID_STATE;
        }
    }
    return ESP_OK;
}

static esp_err_t idle_bus(void)
{
    const gpio_config_t cfg = {
        .pin_bit_mask = ((1ULL << 10) - 1) << JK_PAR_D0,
        .mode = GPIO_MODE_INPUT,
    };
    esp_err_t status = gpio_config(&cfg);
    if (status != ESP_OK) {
        return status;
    }
    return check_input_mode();
}

/* Only sample idle after the partner's trailing clocks and release window.
 * Reading all zeros alone cannot rule out a second driver. */
static bool quiet(void)
{
    int64_t start = esp_timer_get_time();
    do {
        for (int pin = JK_PAR_D0; pin <= JK_PAR_VALID; ++pin) {
            if (gpio_get_level(pin)) {
                return false;
            }
        }
    } while (esp_timer_get_time() - start < QUIET_US);
    return true;
}

#define TRY(call) do { result = (call); if (result != ESP_OK) goto cleanup; } while (0)
#define CLEAN(call) do { esp_err_t e = (call); if (result == ESP_OK) result = e; } while (0)

static esp_err_t round_trip(size_t count)
{
    const parlio_rx_unit_config_t rx_cfg = {
        .clk_src = PARLIO_CLK_SRC_EXTERNAL, .ext_clk_freq_hz = BUS_HZ,
        .exp_clk_freq_hz = BUS_HZ, .clk_in_gpio_num = JK_PAR_CLK,
        .clk_out_gpio_num = -1, .valid_gpio_num = JK_PAR_VALID,
        .data_gpio_nums = DATA_PINS, .data_width = 8,
        .trans_queue_depth = 1, .max_recv_size = sizeof(reply),
        .flags.free_clk = false,
    };
    const parlio_rx_level_delimiter_config_t level = {
        .valid_sig_line_id = 15, .sample_edge = PARLIO_SAMPLE_EDGE_POS,
        .eof_data_len = 0, /* Only VALID falling ends a received frame. */
    };
    const parlio_tx_unit_config_t tx_cfg = {
        .clk_src = PARLIO_CLK_SRC_DEFAULT, .output_clk_freq_hz = BUS_HZ,
        .clk_in_gpio_num = -1, .clk_out_gpio_num = JK_PAR_CLK,
        .valid_gpio_num = JK_PAR_VALID, .data_gpio_nums = DATA_PINS,
        .data_width = 8, .trans_queue_depth = 1,
        .max_transfer_size = sizeof(request), .shift_edge = PARLIO_SHIFT_EDGE_NEG,
        .flags.clk_gate_en = true,
    };
    const parlio_tx_event_callbacks_t tx_cb = {.on_trans_done = tx_done};
    const parlio_rx_event_callbacks_t rx_cb = {.on_receive_done = rx_done};
    const parlio_transmit_config_t transfer = {.idle_value = 0};
    parlio_receive_config_t receive = {0};
    parlio_tx_unit_handle_t tx = NULL;
    parlio_rx_unit_handle_t rx = NULL;
    bool tx_enabled = false, rx_enabled = false;
    int64_t start = 0, arm_us = -1;
    esp_err_t result = ESP_OK;
    received = 0;
    released = false;
    memset(reply, 0, sizeof(reply));

    TRY(parlio_new_rx_unit(&rx_cfg, &rx));
    TRY(parlio_new_rx_level_delimiter(&level, &receive.delimiter));
    TRY(parlio_rx_unit_register_event_callbacks(rx, &rx_cb, NULL));
    TRY(check_input_mode());
    if (!quiet()) {
        result = ESP_ERR_INVALID_STATE;
        goto cleanup;
    }
    TRY(parlio_new_tx_unit(&tx_cfg, &tx));
    TRY(parlio_tx_unit_register_event_callbacks(tx, &tx_cb, NULL));
    TRY(parlio_tx_unit_enable(tx));
    tx_enabled = true;
    start = esp_timer_get_time();
    TRY(parlio_tx_unit_transmit(tx, request, 8 * count, &transfer));
    TRY(parlio_tx_unit_wait_all_done(tx, WAIT_MS));
    if (!released) {
        result = ESP_ERR_INVALID_STATE;
        goto cleanup;
    }
    TRY(check_input_mode());
    TRY(parlio_rx_unit_enable(rx, true));
    rx_enabled = true;
    TRY(parlio_rx_unit_receive(rx, reply, sizeof(reply), &receive));
    arm_us = esp_timer_get_time() - start;
    if (arm_us >= RX_ARM_LIMIT_US) {
        result = ESP_ERR_TIMEOUT;
        goto cleanup;
    }
    TRY(parlio_rx_unit_wait_all_done(rx, WAIT_MS));
    esp_rom_delay_us(QUIET_US);
    TRY(check_input_mode());
    if (received != count || memcmp(reply, request, count) != 0 || !quiet()) {
        result = ESP_ERR_INVALID_RESPONSE;
    }

cleanup:
    /* Fail closed even if TX timed out before the ISR could release the pins. */
    for (int pin = JK_PAR_VALID; pin >= JK_PAR_D0; --pin) {
        CLEAN(gpio_output_disable(pin));
    }
    if (tx_enabled) CLEAN(parlio_tx_unit_disable(tx));
    if (tx) CLEAN(parlio_del_tx_unit(tx));
    if (rx_enabled) CLEAN(parlio_rx_unit_disable(rx));
    if (rx) CLEAN(parlio_del_rx_unit(rx));
    if (receive.delimiter) CLEAN(parlio_del_rx_delimiter(receive.delimiter));
    CLEAN(idle_bus());
    printf("PARLIO tx=%zu rx=%zu released=%d submit_to_rx_us=%" PRId64 " %s\n",
           count, (size_t)received, (int)released, arm_us, esp_err_to_name(result));
    return result;
}

esp_err_t jk_parlio_echo(void)
{
    esp_err_t status = idle_bus();
    if (status != ESP_OK) return status;
    /* Match the FPGA testbench pattern exactly. */
    for (size_t i = 0; i < sizeof(request); ++i) {
        request[i] = (uint8_t)((i * 17) ^ 0xb5);
    }
    esp_rom_delay_us(2000); /* let a previous reply finish after MCU reset */
    for (size_t n = 4; n <= sizeof(request); n *= 2) {
        status = round_trip(n);
        if (status != ESP_OK) break;
    }
    return status;
}
