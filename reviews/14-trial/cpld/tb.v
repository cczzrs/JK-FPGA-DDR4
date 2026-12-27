`timescale 1ns/1ps
module tb; reg clk=0; always #50 clk=~clk;   // 10 MHz，每 ms 200 拍（20 µs），加快运行
 reg base_id_n=1,edge_5v_ok=0,dbg_vbus_ok=1,j2_vbus_ok=0,vsys_ok=1,pwr_key_n=1,pg_3v3=0,pg_core=0,pg_esp=0,fpga_req=1,host_req=0,j2_id_n=1,esp_en=0,edge_otg_id=1,edge_vbus=0,chg_n=1,pwr_flt_n=1,host_flt_n=1,v5_pg=0,dip2_n=1;
 reg [2:0] jog_local=7,jog_edge=7; wire [2:0] jog_fpga,jog_esp; wire start_ok,en_f3v3,en_core,host_en,j2_dis,dis_f3v3,dis_esp,otg_oe_n,screen_oe_n,dbg_oe_n,jtag_oe_n,pair_oe_n,j1_oe_n,base_sel,core_ok,ext5v_wake,oled_vdd,oled_ldo_en,oled_rst_n,int_n,led1,led2;
 reg m_scl=1,m_sda=1; wire sda_oe; tri1 sda; assign sda=m_sda?1'bz:1'b0, sda=sda_oe?1'b0:1'bz; wire scl=m_scl, sda_i=sda;
 pullup(start_ok); pullup(int_n); pulldown(oled_vdd); wire run_en=start_ok&pwr_key_n; ctrl #(.MS(200)) u(.*);
 always @(run_en) if(run_en) begin #20000 pg_esp=run_en; v5_pg=run_en; #100000 esp_en=run_en; end else begin pg_esp=0;esp_en=0;v5_pg=0; end
 always @(en_f3v3) if(en_f3v3) #20000 pg_3v3=en_f3v3; else pg_3v3=0;
 reg corebad=0; always @(en_core) if(en_core&&!corebad) #20000 pg_core=en_core; else pg_core=0;
 integer err=0; task ck(input c,input string m); if(c!==1'b1)begin err=err+1;$display("失败 %0t %0s",$time,m);end endtask
 wire [4:0] sel_oe={otg_oe_n,screen_oe_n,dbg_oe_n,jtag_oe_n,j1_oe_n}; task ms(input integer n); #(n*20000); endtask
 always @(posedge clk) begin if(en_core&&!en_f3v3)begin err=err+1;$display("失败 内核先于 3.3 V %0t",$time);end
  if((dis_f3v3&&en_f3v3)||(dis_esp&&run_en&&pg_esp))begin err=err+1;$display("失败 边供电边放电 %0t",$time);end
  if(oled_ldo_en!=oled_vdd||(oled_rst_n&&!oled_vdd))begin err=err+1;$display("失败 屏幕先后 %0t",$time);end
  if(!screen_oe_n&&!base_sel&&!oled_rst_n)begin err=err+1;$display("失败 屏幕未就绪就接通 %0t",$time);end end
 reg early=0; always @(posedge clk) begin early<=core_ok&&otg_oe_n; if(early&&core_ok&&otg_oe_n)begin err=err+1;$display("失败 开关未接通就通知底板 %0t",$time);end end
 reg psel=0; always @(posedge clk) begin if(base_sel!=psel&&!(&sel_oe))begin err=err+1;$display("失败 未断开就切换 %0t",$time);end psel<=base_sel; end
 // I²C 主机，约 400 kHz
 task h;#1250;endtask
 task st;begin m_sda=1;h;m_scl=1;h;m_sda=0;h;m_scl=0;h;end endtask task sp;begin m_sda=0;h;m_scl=1;h;m_sda=1;h;end endtask
 task wb(input [7:0] v,output a);integer i;begin for(i=7;i>=0;i=i-1)begin m_sda=v[i];h;m_scl=1;h;m_scl=0;end m_sda=1;h;m_scl=1;h;a=!sda;m_scl=0;h;end endtask
 task rb(input last,output [7:0] v);integer i;begin m_sda=1;for(i=7;i>=0;i=i-1)begin h;m_scl=1;h;v[i]=sda;m_scl=0;end m_sda=last;h;m_scl=1;h;m_scl=0;m_sda=1;h;end endtask
 reg a;reg [7:0] v0,v1,v2; task rd3;begin st;wb(8'h84,a);ck(a,"I2C 写地址应答");wb(0,a);ck(a,"I2C 指针应答");st;wb(8'h85,a);ck(a,"I2C 读地址应答");rb(0,v0);rb(0,v1);rb(1,v2);sp;end endtask
 initial begin
  #300;ck(start_ok&&run_en,"自动档 S31 不中断");ms(60);ck(start_ok&&!otg_oe_n&&!dbg_oe_n&&!j1_oe_n&&!jtag_oe_n&&!pair_oe_n,"独立模式接通");ck(core_ok&&led1&&led2,"FPGA 就绪");ck(oled_rst_n&&!screen_oe_n,"屏幕就绪");
  rd3;ck(v0==8'b1001_0000&&v1==8'b1110_0000&&v2==8'h11,"状态寄存器");ck(int_n===1'b1,"读后清中断");chg_n=0;#2000;ck(int_n===1'b0,"状态变化发中断");rd3;ck(v0[3]&&int_n===1'b1,"充电状态");
  st;wb(8'h80,a);ck(!a,"不应答烧录地址 0x40");sp;st;wb(8'h82,a);ck(!a,"不应答测量芯片地址 0x41");sp;
  j2_vbus_ok=1;pwr_flt_n=0;host_flt_n=0;j2_id_n=0;#2000;rd3;ck(v0==8'b1111_1110,"故障与 OTG 状态");pwr_flt_n=1;host_flt_n=1;
  host_req=1;ms(1);ck(host_en,"主机输出开");j2_id_n=1;ms(1);ck(!host_en&&j2_dis,"拔出后放电");ms(80);ck(!j2_dis,"放电结束");host_req=0;
  jog_local=3'b110;jog_edge=3'b011;#2000;ck(jog_fpga==3'b110&&jog_esp==3'b110,"拨轮取本机");
  fpga_req=0;#2000;ck(!core_ok&&en_f3v3&&en_core&&pair_oe_n&&jtag_oe_n,"先撤就绪再断电");ms(20);ck(!en_core&&!en_f3v3&&dis_f3v3&&!otg_oe_n&&!screen_oe_n&&!led2,"FPGA 停止，其余照常");ck(jog_fpga===3'bz&&jog_esp==3'b110,"FPGA 断电侧高阻");
  corebad=1;fpga_req=1;ms(300);ck(!core_ok&&u.ft==255,"上电失败可识别");fpga_req=0;ms(100);corebad=0;fpga_req=1;ms(200);ck(core_ok,"FPGA 恢复");
  v5_pg=0;#2000;ck(screen_oe_n&&!oled_rst_n&&!oled_ldo_en&&!oled_vdd,"5 V 关闭时屏幕复位并同时断电");v5_pg=1;ms(15);ck(!oled_vdd,"屏幕至少断电 15 ms");ms(20);ck(!screen_oe_n,"屏幕恢复");
  pwr_key_n=0;#2000;ck((&sel_oe)&&pair_oe_n&&!start_ok,"按 PWR 立即断开");ms(100);ck(!en_f3v3&&dis_esp&&jog_esp===3'bz&&int_n===1'b1,"按住保持断电");pwr_key_n=1;ms(100);ck(!start_ok,"最短断电时间");ms(400);ck(core_ok&&!otg_oe_n,"松开恢复");
  base_id_n=0;#2000;ck((&sel_oe)&&!pair_oe_n&&!core_ok,"插底板先断开，PARLIO 保持");ms(40);ck(base_sel&&(&sel_oe)&&!oled_vdd&&!core_ok,"底板无 5 V 不接通，屏幕关闭");edge_5v_ok=1;edge_otg_id=0;edge_vbus=1;ms(2);ck(!otg_oe_n&&!dbg_oe_n&&!jtag_oe_n&&!screen_oe_n&&j1_oe_n&&core_ok,"底板接管");ck(jog_esp==3'b011,"拨轮取底板");rd3;ck(v0[2:0]==3'b111,"OTG 状态取底板");
  edge_5v_ok=0;#2000;ck(otg_oe_n&&jog_esp==3'b111&&!core_ok,"底板掉电立即断开");base_id_n=1;ms(60);ck(!base_sel&&!j1_oe_n&&!screen_oe_n,"拔出恢复独立");
  vsys_ok=0;ms(5);ck(!start_ok&&(&sel_oe),"VSYS 失效");dip2_n=0;vsys_ok=1;ms(400);ck(!start_ok,"手动档等待");pwr_key_n=0;ms(30);ck(!start_ok,"按住不启动");pwr_key_n=1;ms(400);ck(start_ok&&core_ok,"手动启动");
  if(err)$display("有 %0d 项失败",err);else $display("仿真全部通过");$finish; end
endmodule
module tb2; reg clk=0; always #50 clk=~clk; wire start_ok; pullup(start_ok); wire run=start_ok; wire ov; pullup(ov);   // 手动档冷上电；屏幕逻辑电源关断时须为高阻
 ctrl #(.MS(200)) u(.clk(clk),.base_id_n(1'b1),.edge_5v_ok(1'b0),.dbg_vbus_ok(1'b1),.j2_vbus_ok(1'b0),.vsys_ok(1'b1),.pwr_key_n(1'b1),.run_en(run),.pg_3v3(1'b0),.pg_core(1'b0),.pg_esp(1'b0),.fpga_req(1'b1),.host_req(1'b0),.j2_id_n(1'b1),.esp_en(1'b0),.edge_otg_id(1'b1),.edge_vbus(1'b0),.chg_n(1'b1),.pwr_flt_n(1'b1),.host_flt_n(1'b1),.v5_pg(1'b0),.dip2_n(1'b0),.jog_local(3'b111),.jog_edge(3'b111),.scl(1'b1),.sda_i(1'b1),.start_ok(start_ok),.oled_vdd(ov));
 initial begin #20000 if(ov!==1'b1)$display("失败 屏幕逻辑电源未放开");if(start_ok!==0)$display("失败 手动档冷上电仍启动");else $display("手动档冷上电保持关机");#5000000 if(start_ok!==0)$display("失败 手动档自行启动");$finish;end endmodule
module tb3; reg clk=0; always #50 clk=~clk; reg up=0; wire start_ok; pullup(start_ok); wire run=start_ok; reg bad=0;   // 拨码、按键的电平在第 100 拍才升高，不得误判
 ctrl #(.MS(200)) u(.clk(clk),.base_id_n(1'b1),.edge_5v_ok(1'b0),.dbg_vbus_ok(1'b1),.j2_vbus_ok(1'b0),.vsys_ok(1'b1),.pwr_key_n(up),.run_en(run),.pg_3v3(1'b0),.pg_core(1'b0),.pg_esp(1'b0),.fpga_req(1'b1),.host_req(1'b0),.j2_id_n(1'b1),.esp_en(1'b0),.edge_otg_id(1'b1),.edge_vbus(1'b0),.chg_n(1'b1),.pwr_flt_n(1'b1),.host_flt_n(1'b1),.v5_pg(1'b0),.dip2_n(up),.jog_local(3'b111),.jog_edge(3'b111),.scl(1'b1),.sda_i(1'b1),.start_ok(start_ok));
 always @(posedge clk) if(start_ok!==1'b1)bad=1;
 initial begin #10000 up=1;#5000000 if(bad)$display("失败 上电时误判拨码或按键");else $display("上电慢升电平不误判");$finish;end endmodule
