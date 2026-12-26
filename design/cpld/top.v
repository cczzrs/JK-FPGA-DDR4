// 正式工程须在 Diamond 中例化 EFB 主 I²C（地址 0x40、I2C_PORT=ENABLE、wb_clk 接 26.6 MHz），接到 cfg_scl/cfg_sda，作烧录端口。
// 开源工具不支持 EFB，这里只保留两个引脚以核对脚位。
module top(input base_id_n,edge_5v_ok,dbg_vbus_ok,j2_vbus_ok,vsys_ok,pwr_key_n,run_en,pg_3v3,pg_core,pg_esp,fpga_req,host_req,j2_id_n,esp_en,edge_otg_id,edge_vbus,chg_n,pwr_flt_n,host_flt_n,v5_pg,dip2_n,
 input [2:0] jog_local,jog_edge,output [2:0] jog_fpga,jog_esp,input scl,inout sda,inout cfg_scl,cfg_sda,
 output start_ok,en_f3v3,en_core,host_en,j2_dis,dis_f3v3,dis_core,dis_esp,otg_oe_n,screen_oe_n,dbg_oe_n,jtag_oe_n,pair_oe_n,j1_oe_n,base_sel,core_ok,ext5v_wake,oled_vdd,oled_ldo_en,oled_rst_n,int_n,led1,led2);
 wire clk,sda_oe,sda_i=sda; assign sda=sda_oe?1'b0:1'bz, cfg_scl=1'bz, cfg_sda=1'bz;
 OSCH #(.NOM_FREQ("26.60")) o(.STDBY(1'b0),.OSC(clk),.SEDSTDBY());
 ctrl c(.*);
endmodule
