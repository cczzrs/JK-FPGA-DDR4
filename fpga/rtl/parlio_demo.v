// Standalone, unverified lab target. All ten wires require external pull-downs.
module parlio_demo(
    input wire CLK_50M,
    inout wire PAR_CLK, PAR_VALID,
    inout wire PAR_D0, PAR_D1, PAR_D2, PAR_D3, PAR_D4, PAR_D5, PAR_D6, PAR_D7
);
    reg [3:0] start = 4'hf;
    always @(posedge CLK_50M)
        start <= {start[2:0], 1'b0};
    parlio_echo link(
        .clk(CLK_50M), .reset(start[3]),
        .data({PAR_D7, PAR_D6, PAR_D5, PAR_D4, PAR_D3, PAR_D2, PAR_D1, PAR_D0}),
        .valid(PAR_VALID), .bus_clk(PAR_CLK), .drive()
    );
endmodule
