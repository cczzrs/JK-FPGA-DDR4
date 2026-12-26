/* Driver substitute for the lab state transitions only. No DMA or timing model. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "board_pins.h"

#define JK_ECHO_HOST_TEST 1
#define DMA_ATTR
#define IRAM_ATTR
#define GPIO_LL_GET_HW(x) NULL
typedef int gpio_dev_t, esp_err_t;
typedef void *parlio_tx_unit_handle_t, *parlio_rx_unit_handle_t;
typedef struct { size_t recv_bytes; } parlio_rx_event_data_t;
typedef void parlio_tx_done_event_data_t;
typedef struct { bool (*on_trans_done)(void *, const void *, void *); } parlio_tx_event_callbacks_t;
typedef struct { bool (*on_receive_done)(void *, const parlio_rx_event_data_t *, void *); } parlio_rx_event_callbacks_t;
typedef struct { uint64_t pin_bit_mask; int mode; } gpio_config_t;
typedef struct { int fun_sel; bool ie, oe, oe_ctrl_by_periph, oe_inv, pu, pd; } gpio_io_config_t;
typedef struct {
    int clk_src, ext_clk_freq_hz, exp_clk_freq_hz, clk_in_gpio_num, clk_out_gpio_num;
    int valid_gpio_num, data_gpio_nums[8], data_width, trans_queue_depth;
    int max_recv_size, max_transfer_size, output_clk_freq_hz, shift_edge;
    struct { bool free_clk, clk_gate_en; } flags;
} parlio_tx_unit_config_t, parlio_rx_unit_config_t;
typedef struct { int valid_sig_line_id, sample_edge, eof_data_len; } parlio_rx_level_delimiter_config_t;
typedef struct { int idle_value; } parlio_transmit_config_t;
typedef struct { void *delimiter; } parlio_receive_config_t;
enum { ESP_OK, ESP_ERR_INVALID_STATE, ESP_ERR_TIMEOUT, ESP_ERR_INVALID_RESPONSE };
enum { PIN_FUNC_GPIO, GPIO_MODE_INPUT, PARLIO_CLK_SRC_DEFAULT, PARLIO_CLK_SRC_EXTERNAL,
       PARLIO_SHIFT_EDGE_NEG, PARLIO_SAMPLE_EDGE_POS };
enum fault { NORMAL, BUS_BUSY, NO_TX_IRQ, OE_STUCK, LATE_ARM, NO_REPLY, SHORT_REPLY, CORRUPT };
static enum fault fault;
static gpio_io_config_t pins[64];
static int64_t now;
static size_t length;
static uint8_t tx_bytes[32];
static uint8_t *rx_bytes;
static int transfers;
static const parlio_rx_event_callbacks_t *rx_callbacks;
static const parlio_tx_event_callbacks_t *tx_callbacks;

static int64_t esp_timer_get_time(void) { return ++now; }
static void esp_rom_delay_us(int us) { now += us; }
static const char *esp_err_to_name(int status) { return status ? "fault injected" : "ESP_OK"; }
static int gpio_config(const gpio_config_t *cfg) {
    assert(cfg->pin_bit_mask == 0x3ff00 && cfg->mode == GPIO_MODE_INPUT);
    for (int i = 8; i <= 17; ++i) pins[i] = (gpio_io_config_t){.ie = true};
    return ESP_OK;
}
static int gpio_get_level(int pin) { return fault == BUS_BUSY && pin == 9; }
static int gpio_get_io_config(int pin, gpio_io_config_t *out) { *out = pins[pin]; return ESP_OK; }
static void gpio_ll_output_disable(gpio_dev_t *hw, int pin) { pins[pin].oe = false; }
static void gpio_ll_set_output_enable_ctrl(gpio_dev_t *hw, int pin, bool peripheral, bool invert) {
    pins[pin].oe_ctrl_by_periph = peripheral || (fault == OE_STUCK && pin == 17);
    pins[pin].oe_inv = invert;
}
static int gpio_output_disable(int pin) {
    pins[pin].oe = pins[pin].oe_ctrl_by_periph = false;
    return ESP_OK;
}
static void check_released(void) {
    for (int i = 8; i <= 17; ++i) {
        assert(pins[i].ie && !pins[i].oe && !pins[i].oe_ctrl_by_periph && !pins[i].oe_inv);
    }
}
static void check_map(const parlio_tx_unit_config_t *cfg) {
    assert(cfg->valid_gpio_num == 17 && cfg->data_width == 8);
    for (int i = 0; i < 8; ++i) assert(cfg->data_gpio_nums[i] == 8 + i);
}
static int parlio_new_rx_unit(const parlio_rx_unit_config_t *cfg, void **rx) {
    check_map(cfg);
    assert(cfg->clk_in_gpio_num == 16 && cfg->clk_out_gpio_num < 0);
    assert(cfg->ext_clk_freq_hz == 1000000 && !cfg->flags.free_clk);
    *rx = pins;
    return ESP_OK;
}
static int parlio_new_rx_level_delimiter(const parlio_rx_level_delimiter_config_t *cfg, void **d) {
    assert(cfg->valid_sig_line_id == 15 && cfg->sample_edge == PARLIO_SAMPLE_EDGE_POS);
    *d = pins;
    return ESP_OK;
}
static int parlio_new_tx_unit(const parlio_tx_unit_config_t *cfg, void **tx) {
    check_map(cfg);
    check_released();
    assert(cfg->clk_in_gpio_num < 0 && cfg->clk_out_gpio_num == 16);
    assert(cfg->output_clk_freq_hz == 1000000 && cfg->shift_edge == PARLIO_SHIFT_EDGE_NEG);
    for (int i = 8; i <= 17; ++i) pins[i].oe = pins[i].oe_ctrl_by_periph = true;
    *tx = pins;
    return ESP_OK;
}
static int parlio_tx_unit_register_event_callbacks(void *unit, const parlio_tx_event_callbacks_t *c, void *arg) {
    tx_callbacks = c;
    return ESP_OK;
}
static int parlio_rx_unit_register_event_callbacks(void *unit, const parlio_rx_event_callbacks_t *c, void *arg) {
    rx_callbacks = c;
    return ESP_OK;
}
static int parlio_tx_unit_transmit(void *unit, const uint8_t *bytes, size_t bits, const parlio_transmit_config_t *cfg) {
    length = bits / 8;
    assert(length == (4U << transfers) && length <= sizeof(tx_bytes));
    for (size_t i = 0; i < length; ++i) assert(bytes[i] == (uint8_t)(i * 17 ^ 0xb5));
    memcpy(tx_bytes, bytes, length);
    ++transfers;
    return ESP_OK;
}
static int parlio_tx_unit_wait_all_done(void *unit, int ms) {
    assert(ms == 5);
    if (fault == NO_TX_IRQ) return ESP_ERR_TIMEOUT;
    tx_callbacks->on_trans_done(unit, NULL, NULL);
    return ESP_OK;
}
static int parlio_rx_unit_enable(void *unit, bool reset) {
    check_released();
    return ESP_OK;
}
static int parlio_rx_unit_receive(void *unit, uint8_t *dst, size_t n, const parlio_receive_config_t *cfg) {
    check_released();
    assert(n >= length && cfg->delimiter);
    rx_bytes = dst;
    if (fault == LATE_ARM) now += 1000;
    return ESP_OK;
}
static int parlio_rx_unit_wait_all_done(void *unit, int ms) {
    assert(ms == 5);
    check_released();
    if (fault == NO_REPLY) return ESP_ERR_TIMEOUT;
    memcpy(rx_bytes, tx_bytes, length);
    if (fault == CORRUPT) rx_bytes[1] ^= 1;
    parlio_rx_event_data_t event = {.recv_bytes = length - (fault == SHORT_REPLY)};
    rx_callbacks->on_receive_done(unit, &event, NULL);
    return ESP_OK;
}
static int success(void *unit) { return ESP_OK; }
#define parlio_tx_unit_enable success
#define parlio_tx_unit_disable success
#define parlio_rx_unit_disable success
#define parlio_del_tx_unit success
#define parlio_del_rx_unit success
#define parlio_del_rx_delimiter success
#include "../main/parlio_echo.c"

int main(void) {
    const int expected[] = { ESP_OK, ESP_ERR_INVALID_STATE, ESP_ERR_TIMEOUT, ESP_ERR_INVALID_STATE,
                             ESP_ERR_TIMEOUT, ESP_ERR_TIMEOUT, ESP_ERR_INVALID_RESPONSE,
                             ESP_ERR_INVALID_RESPONSE };
    for (int i = NORMAL; i <= CORRUPT; ++i) {
        fault = i;
        transfers = 0;
        assert(jk_parlio_echo() == expected[i]);
        assert(transfers == (i == NORMAL ? 4 : i == BUS_BUSY ? 0 : 1));
        check_released();
    }
    puts("PASS: 4 echo lengths, 7 injected faults, no modeled simultaneous drive");
}
