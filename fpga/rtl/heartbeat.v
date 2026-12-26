// ECP5 smoke test for the active-high FPGA inputs of the three LED OR gates.
// Leave the MCU requests low to see this test on the standalone board.
module heartbeat #(
    parameter integer HALF_PERIOD = 25000000
) (
    input  wire CLK_50M,
    output wire FPGA_LED_R,
    output wire FPGA_LED_G,
    output wire FPGA_LED_B
);
    localparam integer W = HALF_PERIOD > 1 ? $clog2(HALF_PERIOD) : 1;
    reg [W-1:0] count = 0;
    reg [2:0] state = 3'b001;
    always @(posedge CLK_50M) begin
        if (count == HALF_PERIOD-1) begin
            count <= 0;
            state <= {state[1:0], state[2]};
        end else begin
            count <= count + 1'b1;
        end
    end
    assign {FPGA_LED_B, FPGA_LED_G, FPGA_LED_R} = state;
endmodule
