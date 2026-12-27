// U1030：开关机与上下电顺序、底板识别、开关使能、OTG 互锁、OLED 供电、拨轮与 OTG 选路、状态汇总。常供 3.3 V 供电。
// 空白或配置期间引脚为高阻带弱下拉。外部电阻保证：S31 可开机，U130、U149 接通本机口，其余开关断开，FPGA 不供电。
module ctrl #(parameter MS=26600)(input clk,
 input base_id_n, edge_5v_ok, dbg_vbus_ok, j2_vbus_ok, vsys_ok, pwr_key_n, run_en,   // RUN_EN 来自 U1040 硬件与门
 input pg_3v3, pg_core, pg_esp, fpga_req, host_req, j2_id_n, esp_en, edge_otg_id, edge_vbus,
 input chg_n, pwr_flt_n, host_flt_n, v5_pg, dip2_n,                                  // 拨码第 2 位：OFF 自动，ON 手动
 input [2:0] jog_local, jog_edge, output [2:0] jog_fpga, jog_esp,
 input scl, input sda_i, output sda_oe,                                              // 数据端口，7 位地址 0x42，只读
 output start_ok, en_f3v3, en_core, host_en, j2_dis, dis_f3v3, dis_esp,
 output otg_oe_n, screen_oe_n, dbg_oe_n, jtag_oe_n, pair_oe_n, j1_oe_n, output reg base_sel, output core_ok, ext5v_wake,
 output oled_vdd, oled_ldo_en, oled_rst_n, int_n, led1, led2);
 // 同步与 1 ms 节拍
 reg [19:0] s0,s1; wire [19:0] in={base_id_n,edge_5v_ok,dbg_vbus_ok,j2_vbus_ok,vsys_ok,pwr_key_n,run_en,pg_3v3,pg_core,pg_esp,fpga_req,host_req,j2_id_n,esp_en,edge_otg_id,edge_vbus,chg_n,pwr_flt_n,host_flt_n,v5_pg};
 always @(posedge clk){s1,s0}<={s0,in};
 wire base_n,e5,d5,j5,vs,key_n,run,p3,pc,pe,freq,hreq,id_n,een,eid,evb,chn,pfn,hfn,v5; assign {base_n,e5,d5,j5,vs,key_n,run,p3,pc,pe,freq,hreq,id_n,een,eid,evb,chn,pfn,hfn,v5}=s1;
 reg [14:0] pre=0; reg tick=0; always @(posedge clk) if(pre==MS-1)begin pre<=0;tick<=1;end else begin pre<=pre+1;tick<=0;end
 reg [4:0] por=0; wire up=&por[4:2]; always @(posedge clk) if(tick&&!up)por<=por+1;
 reg [9:0] blink=0; always @(posedge clk) if(tick)blink<=blink+1;
 // 模式：先断开，识别稳定 16 ms 后切换选择线，再过 2 ms 接通
 reg [4:0] bt=0; reg bl=1; always @(posedge clk) begin bl<=base_n; if(bl!=base_n||!up)bt<=0; else if(tick&&!(&bt))bt<=bt+1; end
 initial base_sel=0; always @(posedge clk) if(bt==16)base_sel<=!base_n;
 wire mode=bt>=18, local_ok=mode&&!base_sel, base_ok=mode&&base_sel, base_io=base_ok&&e5, path=local_ok||base_io;
 // 启动：配置完成后 128 拍（约 4.8 µs）内不驱动，等拨码和按键的上拉把引脚拉高后再读。自动档保持外部上拉，不中断 S31；手动档等按下再松开。断电至少 160 ms
 reg [7:0] rdy=0; always @(posedge clk) if(!rdy[7])rdy<=rdy+1; reg [1:0] dd=0; always @(posedge clk) dd<={dd[0],dip2_n};
 reg [7:0] off=160; reg armed=0, st=1, first=1; assign start_ok=rdy[7]?st:1'bz; wire vg=vs||por<3;   // 监测芯片刚上电的 3 ms 内不判 VSYS
 always @(posedge clk) if(rdy[7]) if(!vg||!key_n)begin st<=0;off<=0;first<=0;armed<=vg&&!key_n; end   // VSYS 失效后手动档须重新按键
   else begin if(tick&&off<160)off<=off+1; if(first)begin st<=dd[1];first<=0; end else if(off==160&&(dd[1]||armed))st<=1; end
 // S31 电源就绪
 reg [3:0] et=0; always @(posedge clk) if(!run||!pe)et<=0; else if(tick&&et!=10)et<=et+1;
 wire esp_ok=et==10&&run&&pe, e_alive=esp_ok&&een;
 // FPGA：3.3 V → 1.1/2.5 V → 就绪；关断相反，先撤就绪
 localparam OFF=0,UP3=1,UPC=2,ON=3,DN0=4,DNC=5,DN3=6; reg [2:0] q=OFF; reg [5:0] t=0; reg fpga_ok=0; wire want=run&&freq&&up;
 reg [7:0] ft=0; always @(posedge clk) if(!want||fpga_ok)ft<=0; else if(tick&&ft!=255)ft<=ft+1;   // 255 ms 未就绪视为上电失败
 always @(posedge clk) begin if(tick&&!(&t))t<=t+1; fpga_ok<=(q==ON)&&want&&p3&&pc;
  case(q) OFF:if(want)begin q<=UP3;t<=0;end
   UP3:if(!want)begin q<=DN3;t<=0;end else if(!p3)t<=0; else if(t==3)begin q<=UPC;t<=0;end
   UPC:if(!want||!p3)begin q<=DN0;t<=0;end else if(!pc)t<=0; else if(t==10)q<=ON;
   ON:if(!want||!p3||!pc)begin q<=DN0;t<=0;end
   DN0:if(t==2)begin q<=DNC;t<=0;end
   DNC:if(t==10)begin q<=DN3;t<=0;end
   DN3:if(t==60)q<=OFF;
   default:q<=OFF; endcase end
 assign en_f3v3=q!=OFF&&q!=DN3, en_core=q==UPC||q==ON||q==DN0, dis_f3v3=q==OFF||q==DN3, dis_esp=!run&&rdy[7], core_ok=fpga_ok&&path;   // 触点 116 与信号开关同时有效，底板 5 V 消失时一起撤
 // OTG 主机：仅独立模式且识别为主机；关断后放电 60 ms
 reg he=0; reg [5:0] ht=0; always @(posedge clk) begin he<=local_ok&&esp_ok&&hreq&&!id_n; if(he)ht<=60; else if(tick&&ht!=0)ht<=ht-1; end
 assign host_en=he, j2_dis=!he&&ht!=0;
 // OLED：逻辑与驱动电源同开同关，避免 U3060 关断放电时逻辑电源倒灌。通电 7 ms 释放复位，再过 2 ms 接通 I²C。关断后至少 20 ms 才重开。逻辑电源关断时为高阻，屏幕手册不允许拉到地
 reg [4:0] o=0; wire oon=local_ok&&esp_ok&&v5; always @(posedge clk) if(o>10)begin if(tick)o<=o+5'd1; end
   else if(!oon)begin if(o!=0)o<=11; end else if(tick&&o<10)o<=o+5'd1;
 assign oled_ldo_en=oon&&o!=0&&o<=10, oled_vdd=oled_ldo_en?1'b1:1'bz, oled_rst_n=oon&&o>=8&&o<=10; wire oled_ok=oon&&o==10;
 // 开关使能，任一条件失效立即断开
 assign otg_oe_n=!(esp_ok&&path), screen_oe_n=!(esp_ok&&(base_io||(local_ok&&oled_ok))), dbg_oe_n=!(esp_ok&&path), j1_oe_n=!(local_ok&&esp_ok&&d5),
  jtag_oe_n=!(fpga_ok&&(base_io||(local_ok&&e_alive))), pair_oe_n=!(esp_ok&&fpga_ok);
 assign ext5v_wake=esp_ok?(e5||d5):1'bz;
 // 拨轮低有效，三向；未接通时按松开处理。各侧断电时输出高阻
 reg [2:0] j0,j1; wire [2:0] jw=local_ok?jog_local:base_io?jog_edge:3'b111; always @(posedge clk){j1,j0}<={j0,jw};
 assign jog_fpga=fpga_ok?j1:3'bz, jog_esp=esp_ok?j1:3'bz;
 // 状态：地址 0 = {5V 正常, OTG 故障, 输入故障, FPGA 正常, 充电中, VBUS 有效, OTG 主机, 底板}；1 = {OLED 就绪, S31 就绪, 自动开机, 0…}；2 = 版本
 wire [7:0] stat={v5,!hfn,!pfn,fpga_ok,!chn,path&&(base_sel?evb:j5),path&&!(base_sel?eid:id_n),base_sel}; wire [7:0] st1={oled_ok,esp_ok,dd[1],5'b0};
 reg [7:0] seen=0; wire rd0; reg pend=0; always @(posedge clk) if(!esp_ok)begin pend<=0;seen<=stat;end else if(rd0)begin seen<=stat;pend<=0;end else if(stat!=seen)pend<=1;
 assign int_n=(esp_ok&&pend)?1'b0:1'bz;
 i2c_ro i(clk,esp_ok,scl,sda_i,sda_oe,stat,st1,rd0);
 assign led1=1'b1, led2=fpga_ok||(ft==255&&blink[8]);
endmodule
// 只读从机：写 1 字节设地址，读时自动递增。总线 ≤ 400 kHz
module i2c_ro(input clk,en,scl,sda,output reg oe,input [7:0] r0,r1,output reg rd0);
 reg [2:0] c=7,d=7; always @(posedge clk) begin c<={c[1:0],scl}; d<={d[1:0],sda}; end
 wire up=c[2:1]==2'b01, dn=c[2:1]==2'b10, sta=c[2]&&c[1]&&d[2:1]==2'b10, sto=c[2]&&c[1]&&d[2:1]==2'b01;
 localparam I=0,A=1,W=2,R=3; reg [1:0] s=I; reg [3:0] n=0; reg [7:0] sh=0; reg [1:0] p=0; reg hit=0,nak=0;
 function [7:0] g(input [1:0] a); g=a==0?r0:a==1?r1:a==2?8'h11:8'h00; endfunction
 initial oe=0;
 always @(posedge clk) begin rd0<=0;
  if(!en||sto)begin s<=I;oe<=0;end else if(sta)begin s<=A;n<=0;oe<=0;hit<=0;end
  else case(s)
   A,W:if(up)begin if(n<8)sh<={sh[6:0],d[1]}; n<=n+1; end
    else if(dn)begin if(n==8)begin if(s==A)begin hit<=sh[7:1]==7'h42;oe<=sh[7:1]==7'h42;end else begin p<=sh[1:0];oe<=1;end end
      else if(n==9)begin n<=0; if(s==A)begin if(!hit)begin s<=I;oe<=0;end else if(sh[0])begin s<=R;sh<=g(p);oe<=!(g(p)>>7);rd0<=p==0;end else begin s<=W;oe<=0;end end else oe<=0; end end
   R:if(up)begin if(n==8)nak<=d[1]; n<=n+1; end
    else if(dn)begin if(n<8)begin sh<={sh[6:0],1'b0};oe<=!sh[6];end else if(n==8)begin oe<=0;p<=p+1;end
      else begin n<=0; if(nak)begin s<=I;oe<=0;end else begin sh<=g(p);oe<=!(g(p)>>7);rd0<=p==0;end end end
   default:; endcase end
endmodule
