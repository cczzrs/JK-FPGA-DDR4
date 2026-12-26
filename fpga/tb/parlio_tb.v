`timescale 1ns/1ps
module parlio_tb;
    reg clk = 0, reset = 1;
    always #10 clk = !clk;
    reg mcu = 0, mc = 0, mv = 0;
    reg [7:0] md = 0;
    wire drive;
    wire [7:0] data;
    wire bus_clk, valid;
    // Use weak zero drivers instead of tri0 so the bench can disconnect them
    // to prove electrical high impedance (all ten signals must read Z).
    reg pulls = 1;
    bufif1 (weak0, weak1) pv(valid, 1'b0, pulls);
    bufif1 (weak0, weak1) pc(bus_clk, 1'b0, pulls);
    genvar k;
    generate for (k=0; k<8; k=k+1) begin: pd
        bufif1 (weak0, weak1) pb(data[k], 1'b0, pulls);
    end endgenerate
    assign {valid, bus_clk, data} = mcu ? {mv, mc, md} : 10'bz;
    parlio_echo dut(.clk(clk), .reset(reset), .data(data), .bus_clk(bus_clk), .valid(valid), .drive(drive));
    always @(posedge clk)
        if (mcu && drive) $fatal(1, "both drivers active");

    function [7:0] pattern(input integer n);
        pattern = (n * 17) ^ 8'hb5;
    endfunction

    task check_z;
        begin
            pulls = 0;
            #1;
            if ({valid, bus_clk, data} !== 10'bz) $fatal(1, "bus not released");
            pulls = 1;
        end
    endtask

    task send(input integer n);
        integer i;
        begin
            if (drive !== 0) $fatal(1, "unexpected reply");
            mcu = 1; mv = 1; mc = 0;
            for (i = 0; i < n; i = i + 1) begin
                md = pattern(i);
                #500; mc = 1; #500; mc = 0;
            end
            mv = 0;
            // MCU continues to drive the final byte for 7 us, then unmaps TX.
            #7000; mcu = 0;
        end
    endtask

    task roundtrip(input integer n);
        integer i;
        time started;
        begin
            #11317;
            send(n);
            started = $time - 7000;
            @(posedge drive);
            if ($time - started < 1000000 || $time - started > 1000100)
                $fatal(1, "incorrect turnaround");
            for (i=0; i<n+8; i=i+1) begin
                @(posedge bus_clk);
                if (i<4 || i>=n+4) begin
                    if (valid !== 0) $fatal(1, "invalid framing clocks");
                end else if (valid !== 1 || data !== pattern(i-4))
                    $fatal(1, "bad payload byte %0d", i-4);
                started = $time;
                @(negedge bus_clk);
                if ($time - started != 500) $fatal(1, "incorrect SCLK high pulse");
            end
            @(negedge drive);
            #1; check_z();
            $display("PASS %0d byte round trip", n);
        end
    endtask

    task no_reply;
        integer i;
        begin
            for (i=0; i<56000; i=i+1) begin
                @(posedge clk);
                if (drive !== 0) $fatal(1, "reply after rejected frame");
            end
            check_z();
        end
    endtask

    initial begin
        #25000000;
        $fatal(1, "bench timeout");
    end
    initial begin
        #107; check_z(); reset = 0;
        roundtrip(4);
        roundtrip(8);
        roundtrip(16);
        roundtrip(32);
        // Loss of clock mid-frame with VALID stuck high.
        #10000; mcu = 1; mv = 1; md = 8'h55;
        #500; mc = 1; #500; mc = 0; #101000; mcu = 0; mv = 0;
        no_reply();
        roundtrip(4);
        // Buffer overflow and a second frame arriving in the guard window.
        #10000; send(33); no_reply();
        send(4); #100000; send(4); no_reply();
        // MCU holds nonzero data past the release deadline.
        send(4); mcu = 1; md = 8'hff; #1010000; mcu = 0; no_reply();
        // Interrupted active transmit must release all lines immediately.
        send(8); @(posedge drive); @(posedge valid); #250;
        reset = 1; #1; check_z(); #100; reset = 0;
        roundtrip(8);
        $display("PASS stall, overflow, overlapping request, stuck line, reset, high-Z and recovery");
        $finish;
    end
endmodule
