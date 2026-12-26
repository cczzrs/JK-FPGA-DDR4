// DESTRUCTIVE standalone U3 test. Configuring this image overwrites SDRAM.
// All state runs on the external 50 MHz PCLK. A registered divide-by-two
// output drives U3. Command/data change on its falling edge (20 ns nominal
// margin to the sampling rising edge, before routing and board delays).
module sdram_bist #(
    parameter [23:0] LAST_WORD = 24'hffffff
)(
    input  wire CLK_50M,
    output reg SDRAM_CLK = 0,
    output wire SDRAM_CKE,
    output wire SDRAM_CS_N, SDRAM_RAS_N, SDRAM_CAS_N, SDRAM_WE_N,
    output reg [12:0] SDRAM_A = 0,
    output reg [1:0] SDRAM_BA = 0,
    output wire [1:0] SDRAM_DQM,
    inout wire [15:0] SDRAM_DQ,
    output wire FPGA_LED_R, FPGA_LED_G, FPGA_LED_B
);
    // 3-bit codes ordered as RAS#, CAS#, WE#. CKE asserted, CS# always low.
    localparam NOP = 3'b111, ACT = 3'b011, READ = 3'b101, WRITE = 3'b100,
               PRE = 3'b010, REFRESH = 3'b001, MRS = 3'b000;
    reg [2:0] command = NOP;
    assign SDRAM_CKE = 1;
    assign SDRAM_CS_N = 0;
    assign {SDRAM_RAS_N, SDRAM_CAS_N, SDRAM_WE_N} = command;
    assign SDRAM_DQM = 2'b00;
    reg [12:0] init_count = 0;
    reg [3:0] tick = 0;
    reg [23:0] address = 0;
    reg reading = 0, high_pattern = 0;
    reg [15:0] capture;
    reg [15:0] write_data = 0;
    reg output_enable = 0;
    reg failed = 0, completed = 0;
    // Both passes together cover all 24 word-address bits.
    wire [15:0] expected = high_pattern ? ~address[23:8] : address[15:0];
    assign SDRAM_DQ = output_enable ? write_data : 16'bz;
    assign FPGA_LED_R = failed;
    assign FPGA_LED_G = completed && !failed;
    assign FPGA_LED_B = reading;

    always @(posedge CLK_50M) begin
        SDRAM_CLK <= !SDRAM_CLK;
        if (SDRAM_CLK) begin
            command <= NOP;
            output_enable <= 0;
            if (init_count < 5020) begin
                // 200 us of NOPs, PRECHARGE ALL, two refreshes, CL2/BL1.
                init_count <= init_count + 1'b1;
                case (init_count)
                    5000: begin command <= PRE; SDRAM_A <= 13'h400; end
                    5004, 5008: command <= REFRESH;
                    5012: begin command <= MRS; SDRAM_A <= 13'h020; end
                    default: command <= NOP;
                endcase
            end else begin
                tick <= tick + 1'b1;
                case (tick)
                    0: begin
                        SDRAM_BA <= address[1:0];
                        SDRAM_A <= address[23:11];
                        command <= ACT;
                    end
                    2: begin
                        SDRAM_A <= {4'b0000, address[10:2]};
                        command <= reading ? READ : WRITE;
                        output_enable <= !reading;
                        write_data <= expected;
                    end
                    // U3 read latency 2. Sample 20 ns after the CL2 edge.
                    5: if (reading) capture <= SDRAM_DQ;
                    6: begin
                        if (reading && (capture != expected)) failed <= 1;
                        SDRAM_A <= 13'h400;
                        command <= PRE;
                    end
                    8: begin
                        if (address == LAST_WORD) begin
                            address <= 0;
                            reading <= !reading;
                            if (reading) begin
                                high_pattern <= !high_pattern;
                                if (high_pattern) completed <= 1;
                            end
                        end else address <= address + 1'b1;
                        // 16 x 9 + 4 = 148 cycles between refreshes.
                        if (address[3:0] != 15 && address != LAST_WORD) tick <= 0;
                    end
                    9: command <= REFRESH;
                    12: tick <= 0;
                endcase
            end
        end
    end
endmodule
