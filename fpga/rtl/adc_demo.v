// External clock manual scan. Mode 3, 6.25 MHz serial clock at 50 MHz PCLK.
// A fresh power-up of the ADC with default single-ended settings is assumed.
module max11125_scan(
    input wire clk, dout,
    output reg sclk = 1,
    output reg cs_n = 1,
    output reg din = 0,
    output wire cnvst_n,
    output reg [11:0] sample = 0,
    output reg [2:0] channel = 0,
    output reg strobe = 0
);
    assign cnvst_n = 1'b1;
    reg [2:0] request = 0;
    reg [15:0] tx = 0, rx = 0;
    reg [7:0] tick = 0;
    reg [1:0] warm = 0;
    always @(posedge clk) begin
        strobe <= 0;
        tick <= tick + 1'b1;
        if (tick == 0) begin
            cs_n <= 0;
            // SCAN=0001, CHSEL=0..7, CHAN_ID=1.
            tx <= {5'b00001, 1'b0, request, 7'b0000100};
        end else if (tick <= 128) begin
            if (tick[2:0] == 4) begin
                sclk <= 0;
                din <= tx[15];
                tx <= {tx[14:0],1'b0};
            end else if (tick[2:0] == 0) begin
                sclk <= 1;
                rx <= {rx[14:0],dout};
            end
        end else if (tick == 132) begin
            cs_n <= 1;
            request <= request + 1'b1;
            if (warm != 3) warm <= warm + 1'b1;
            else if (!rx[15]) begin
                channel <= rx[14:12];
                sample <= rx[11:0];
                strobe <= 1;
            end
        end else if (tick == 143) tick <= 0;
    end
endmodule

module adc_demo(
    input wire CLK_50M, ADC_DOUT,
    output wire ADC_SCLK, ADC_CS_N, ADC_DIN, ADC_CNVST_N,
    input wire HMI_KEY_R, HMI_KEY_G, HMI_KEY_B, HMI_JOG_L, HMI_JOG_R, HMI_JOG_P,
    output wire FPGA_LED_R, FPGA_LED_G, FPGA_LED_B
);
    wire [11:0] sample;
    wire [2:0] channel;
    wire strobe;
    max11125_scan adc(.clk(CLK_50M), .dout(ADC_DOUT), .sclk(ADC_SCLK),
        .cs_n(ADC_CS_N), .din(ADC_DIN), .cnvst_n(ADC_CNVST_N),
        .sample(sample), .channel(channel), .strobe(strobe));
    reg [5:0] meta = 0, pressed = 0;
    reg [2:0] display = 0;
    always @(posedge CLK_50M) begin
        meta <= ~{HMI_KEY_B, HMI_KEY_G, HMI_KEY_R, HMI_JOG_P, HMI_JOG_R, HMI_JOG_L};
        pressed <= meta;
        if (strobe && channel == pressed[5:3]) display <= sample[11:9];
    end
    assign {FPGA_LED_B, FPGA_LED_G, FPGA_LED_R} = display | pressed[2:0];
endmodule
