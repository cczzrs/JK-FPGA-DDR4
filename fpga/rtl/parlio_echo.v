// Lab bring-up only. 50 MHz oversampling of a 1 MHz source-synchronous bus.
// One outstanding request, no unsolicited MCU transmissions. See docs/ecp5.md.
module parlio_echo #(
    parameter integer GUARD_TICKS = 50000, // 1 ms from the falling edge of VALID
    parameter integer RX_TIMEOUT_TICKS = 5000,
    parameter integer QUIET_TICKS = 250,
    parameter integer HALF_TICKS = 25
)(
    input wire clk,
    input wire reset,
    inout wire [7:0] data,
    inout wire bus_clk,
    inout wire valid,
    output wire drive
);
    localparam WAIT_LOW = 3'd0, RECEIVE = 3'd1, GUARD = 3'd2,
               PREAMBLE = 3'd3, PAYLOAD = 3'd4, TRAILER = 3'd5, RELEASE_BUS = 3'd6;
    localparam integer TIME_W = $clog2(GUARD_TICKS + RX_TIMEOUT_TICKS + QUIET_TICKS + HALF_TICKS + 1);
    reg [2:0] state;
    reg [TIME_W-1:0] timer;
    reg [5:0] length;
    reg [4:0] pos;
    reg [7:0] payload [0:31];
    reg [2:0] pulses;
    reg tx_clk, tx_valid, tx_en;
    wire [7:0] tx_data = tx_valid ? payload[pos] : 8'b0;
    assign drive = tx_en && !reset;
    assign data = drive ? tx_data : 8'bz;
    assign bus_clk = drive ? tx_clk : 1'bz;
    assign valid = drive ? tx_valid : 1'bz;

    // Sample away from data transitions. Data must be stable around the rising
    // edge of the forwarded clock. This is not a high-speed CDC implementation.
    (* ASYNC_REG="TRUE" *) reg [9:0] meta, sampled;
    reg delayed_clk;
    wire rx_valid = sampled[9];
    wire rise = sampled[8] && !delayed_clk;
    always @(posedge clk) begin
        if (reset) begin
            meta <= 0;
            sampled <= 0;
            delayed_clk <= 0;
        end else begin
            meta <= {valid, bus_clk, data};
            sampled <= meta;
            delayed_clk <= sampled[8];
        end
    end

    // Require quiet after reset, a malformed frame or a reply. Seeing all
    // zeros cannot prove that a remote zero-valued output has been disabled.
    always @(posedge clk) begin
        if (reset) begin
            state <= WAIT_LOW;
            tx_en <= 0;
            tx_clk <= 0;
            tx_valid <= 0;
            length <= 0;
            timer <= 0;
            pos <= 0;
            pulses <= 0;
        end else begin
            case (state)
                WAIT_LOW: begin
                    length <= 0;
                    if (sampled != 0) timer <= 0;
                    else if (timer == QUIET_TICKS - 1) begin
                        timer <= 0;
                        state <= RECEIVE;
                    end else timer <= timer + 1'b1;
                end
                RECEIVE: begin
                    if (!rx_valid) begin
                        timer <= 0;
                        if (length != 0) state <= GUARD;
                    end else if (rise) begin
                        timer <= 0;
                        if (length == 32) state <= WAIT_LOW;
                        else begin
                            payload[length[4:0]] <= sampled[7:0];
                            length <= length + 1'b1;
                        end
                    end else if (timer == RX_TIMEOUT_TICKS - 1) begin
                        state <= WAIT_LOW;
                        timer <= 0;
                    end else timer <= timer + 1'b1;
                end
                GUARD: begin
                    if (rx_valid || (timer >= GUARD_TICKS - QUIET_TICKS && sampled != 0)) begin
                        state <= WAIT_LOW;
                        timer <= 0;
                    end else if (timer == GUARD_TICKS - 1) begin
                        state <= PREAMBLE;
                        tx_en <= 1;
                        tx_clk <= 0;
                        tx_valid <= 0;
                        timer <= 0;
                        pos <= 0;
                        pulses <= 0;
                    end else timer <= timer + 1'b1;
                end
                PREAMBLE, PAYLOAD, TRAILER: begin
                    if (timer == HALF_TICKS - 1) begin
                        timer <= 0;
                        tx_clk <= !tx_clk;
                        if (tx_clk) begin // falling edge sets up next byte
                            if (state == PAYLOAD) begin
                                if ({1'b0, pos} + 6'd1 == length) begin
                                    tx_valid <= 0;
                                    state <= TRAILER;
                                end else pos <= pos + 1'b1;
                            end else if (pulses == 3) begin
                                pulses <= 0;
                                if (state == PREAMBLE) begin
                                    tx_valid <= 1;
                                    state <= PAYLOAD;
                                end else state <= RELEASE_BUS;
                            end else pulses <= pulses + 1'b1;
                        end
                    end else timer <= timer + 1'b1;
                end
                RELEASE_BUS: begin
                    if (timer == HALF_TICKS - 1) begin
                        tx_en <= 0;
                        state <= WAIT_LOW;
                        timer <= 0;
                    end else timer <= timer + 1'b1;
                end
                default: begin
                    state <= WAIT_LOW;
                    tx_en <= 0;
                    tx_clk <= 0;
                    tx_valid <= 0;
                    timer <= 0;
                end
            endcase
        end
    end
endmodule
