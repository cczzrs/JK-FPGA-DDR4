`timescale 1ns/1ps
module adc_tb;
    reg clk = 0, dout = 0;
    reg [2:0] keys = 3'b111, jog = 3'b111;
    always #10 clk = !clk;
    wire sclk, cs_n, din, cnv;
    wire [2:0] led;
    adc_demo dut(clk, dout, sclk, cs_n, din, cnv, keys[0], keys[1], keys[2],
        jog[0], jog[1], jog[2], led[0], led[1], led[2]);
    integer frames = 0, bits = 0, i;
    reg [15:0] out = 0, in = 0;
    reg [2:0] previous = 0;
    time last = 0;
    always @(negedge cs_n) begin
        if (!sclk || !cnv || (frames > 0 && $time-last != 2880)) $fatal(1,"CS timing");
        last = $time;
        bits = 0;
        out = {1'b0, previous, previous, 9'h155};
    end
    always @(negedge sclk) begin
        if (cs_n) $fatal(1,"extra clock");
        dout <= #15 out[15];
        out <= {out[14:0],1'b0};
    end
    always @(posedge sclk) if (!cs_n) begin
        in = {in[14:0],din};
        bits = bits + 1;
    end
    always @(posedge cs_n) if ($time > 0) begin
        if (bits != 16 || in !== (16'h0804 | ((frames % 8) << 7))) $fatal(1,"bad command %h", in);
        #1;
        if (frames >= 3 && (!dut.strobe || dut.channel !== previous ||
            dut.sample !== {previous,9'h155})) $fatal(1,"bad return");
        previous = in[9:7];
        frames = frames + 1;
    end
    initial begin
        #500000; $fatal(1,"timeout");
    end
    initial begin
        for (i=0; i<8; i=i+1) begin
            keys = ~i[2:0];
            repeat (12) @(posedge cs_n);
            #100;
            if (led !== i[2:0]) $fatal(1,"key selection or LED order");
        end
        keys = 7;
        repeat (10) @(posedge cs_n);
        for (i=0; i<3; i=i+1) begin
            jog = ~(3'b001 << i);
            #100;
            if (led !== (3'b001 << i)) $fatal(1,"jog inputs");
        end
        $display("PASS MAX11125 manual scan, %0d frames, 8 channel IDs, six inputs and RGB", frames);
        $finish;
    end
endmodule
