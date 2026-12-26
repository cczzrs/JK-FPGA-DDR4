`timescale 1ns/1ps
// Protocol monitor + reduced-density x16, BL1, CL2 behavioural model.
// It checks the commands actually received at SDRAM pins, not DUT state.
module sdram_tb;
    reg clk = 0;
    always #10 clk = !clk;
    wire cs_n, ras_n, cas_n, we_n, ck, cke;
    wire red, green, blue;
    wire [12:0] a;
    wire [1:0] ba, dqm;
    wire [15:0] dq;
    sdram_bist #(.LAST_WORD(24'h000fff)) dut (
        .CLK_50M(clk), .SDRAM_CLK(ck), .SDRAM_CKE(cke),
        .SDRAM_CS_N(cs_n), .SDRAM_RAS_N(ras_n), .SDRAM_CAS_N(cas_n),
        .SDRAM_WE_N(we_n), .SDRAM_DQM(dqm), .SDRAM_BA(ba), .SDRAM_A(a),
        .SDRAM_DQ(dq), .FPGA_LED_R(red), .FPGA_LED_G(green), .FPGA_LED_B(blue)
    );
    reg [15:0] ram [0:4095];
    reg [15:0] out;
    reg oe = 0;
    assign dq = oe ? out : 16'bz;
    integer cyc = 0, refreshes = 0, last_ref = 0, last_pre = -9, last_act = 0;
    integer writes = 0, reads = 0, addr, pending_addr;
    integer due = -1, max_gap = 0, poison;
    reg active = 0, configured = 0, precharged = 0;
    reg [1:0] bank;
    reg [12:0] row;
    initial poison = $test$plusargs("corrupt");
    always @(posedge ck) begin
        cyc = cyc + 1;
        if (cyc > 170000) $fatal(1, "test timeout");
        if (cs_n !== 0 || cke !== 1 || dqm !== 0) $fatal(1, "CS, CKE or DQM");
        if (configured && cyc-last_ref > 195) $fatal(1, "refresh overdue");
        if (cyc == due) begin
            out <= #5.4 ram[pending_addr] ^ ((poison && pending_addr == 42) ? 16'd1 : 16'd0);
            oe <= #5.4 1;
        end else oe <= #5.4 0;
        case ({ras_n, cas_n, we_n})
            3'b111: ; // NOP
            3'b010: begin
                if (a[10] !== 1 || cyc < 5000) $fatal(1, "PRE sequence");
                if (active && cyc-last_act < 5) $fatal(1, "short tRAS");
                last_pre = cyc;
                precharged = 1;
                active = 0;
            end
            3'b001: begin
                if (!precharged || active || cyc-last_ref < 3 || cyc-last_pre < 2)
                    $fatal(1, "invalid AUTO REFRESH");
                if (configured && cyc-last_ref > max_gap) max_gap = cyc-last_ref;
                last_ref = cyc;
                refreshes = refreshes + 1;
            end
            3'b000: begin
                if (refreshes < 2 || active || a !== 13'h020 || ba !== 0)
                    $fatal(1, "bad CL2, BL1 initialization");
                configured = 1;
            end
            3'b011: begin
                if (!configured || active || cyc-last_pre < 2 || cyc-last_ref < 3)
                    $fatal(1, "bad ACTIVE");
                last_act = cyc;
                active = 1;
                row = a;
                bank = ba;
            end
            3'b100, 3'b101: begin
                if (!active || bank !== ba || a[12:9] !== 0 || cyc-last_act < 2)
                    $fatal(1, "bad access");
                addr = {row, a[8:0], ba};
                if (addr >= 4096) $fatal(1, "unexpected row");
                if (!we_n) begin
                    if (addr != writes%4096 || ^dq === 1'bx || oe ||
                        dq !== (writes < 4096 ? addr[15:0] : ~addr[23:8]))
                        $fatal(1, "write data/order/contention at %d", addr);
                    ram[addr] = dq;
                    writes = writes + 1;
                end else begin
                    if (addr != reads%4096 || dq !== 16'bz) $fatal(1, "read turn");
                    pending_addr = addr;
                    due = cyc + 2;
                    reads = reads + 1;
                end
            end
            default: $fatal(1, "invalid command");
        endcase
        if (reads == 8192 && !blue) begin
            if (writes != 8192 || red !== poison[0] || green !== !poison[0])
                $fatal(1, "wrong result");
            $display("PASS SDRAM: 2 patterns x 4096 words, max refresh gap %0d cycles, injected fault=%0d", max_gap, poison);
            $finish;
        end
    end
endmodule
