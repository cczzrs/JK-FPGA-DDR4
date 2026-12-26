`timescale 1ns/1ps
module heartbeat_tb;
    reg clk = 0;
    wire [2:0] request;
    integer i;
    always #10 clk = ~clk;
    heartbeat #(.HALF_PERIOD(5)) dut (
        .CLK_50M(clk), .FPGA_LED_R(request[0]),
        .FPGA_LED_G(request[1]), .FPGA_LED_B(request[2])
    );
    initial begin
        #1;
        if (request !== 3'b001) $fatal(1, "power-up request");
        for (i=1; i<=45; i=i+1) begin
            @(negedge clk);
            if (request !== (3'b001 << ((i / 5) % 3)))
                $fatal(1, "request %b on edge %0d", request, i);
        end
        $display("PASS RGB rotation, 45 rising edges");
        $finish;
    end
endmodule
