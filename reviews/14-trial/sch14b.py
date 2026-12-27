"""其余原理图页。由 sch14.py 载入，沿用它的画图函数。信号按各引脚表连接，跨页的用全局标签，只在本页用的用本地标签。"""
import json,collections
rd=lambda p:list(csv.DictReader(open(p,encoding='utf-8-sig')))
RAIL={'5V_BUS','VSYS','AON_3V3','ESP_3V3','FPGA_3V3','FPGA_2V5','FPGA_1V1','V5_BUF','TF_3V3','GND'}
BI='bidirectional'
def net(t,x,y,s='r',k=BI,L=1):
    """在 (x,y) 处引出一段线并放标签、电源符号或悬空标记。"""
    if t in(None,'NC'):nc((x,y));return
    e=x+(L if s=='r' else -L);w((x,y),(e,y))
    if t in RAIL:put(t,e,y)
    else:body.append((t,e,y,s,k));ENDS.append((e,y))
def globals_():
    c=collections.defaultdict(set)
    for n,p in enumerate(PAGES):
        for b in p[4]:
            if not isinstance(b,str):c[b[0]].add(n)
            else:
                m=re.match(r'\(global_label "([^"]*)"',b)
                if m:c[m[1]]|={n,-1}
    return {k for k,v in c.items() if len(v)>1}
def label_(b,g):
    t,x,y,s,k=b;a,j=(180,'right') if s=='l' else (0,'left');at=f'(at {f((x+2)*U)} {f((y+2)*U)} {a})'
    if t in g:return f'(global_label "{t}" (shape {k}) {at} (fields_autoplaced yes) {eff(just=j)} (uuid "{uid(f"g:{t}:{x}:{y}")}") (property "Intersheetrefs" "" (at 0 0 0) {eff(hide=True)}))'
    return f'(label "{t}" {at} {eff(just=j+" bottom")} (uuid "{uid(f"l:{t}:{x}:{y}")}"))'
def msym(name,units,ref='U'):
    """units：[(左脚, 右脚, 上脚, 下脚, 半宽, 顶, 底, 标题)]，脚为 (编号, 名称, 位置, 类型)。"""
    s=f'(symbol "{name}" (pin_numbers (hide no)) (pin_names (offset 0.762) (hide no)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
    for k,v in (('Reference',ref),('Value',name),('Footprint',''),('Datasheet',''),('Description','')):s+=f'(property "{k}" "{v}" (at 0 0 0) {eff(hide=k not in ("Reference","Value"))})'
    for i,(L,R_,T,B,h,top,bot,cap) in enumerate(units,1):
        p=[(n,t,-h-2,y,0,k) for n,t,y,k in L]+[(n,t,h+2,y,180,k) for n,t,y,k in R_]+[(n,t,x,top-2,270,k) for n,t,x,k in T]+[(n,t,x,bot+2,90,k) for n,t,x,k in B]
        LIB[name if i==1 else f'{name}#{i}']={q[0]:(q[2],q[3]) for q in p}
        c=f'(text "{cap}" (at 0 {f(-(top+1)*U)} 0) {eff(1.5)})' if cap else ''
        s+=f'(symbol "{name}_{i}_1" {rect(-h,top,h,bot)}{c}'+''.join(f'(pin {k} line (at {f(x*U)} {f(-y*U)} {a}) (length {f(2*U)}) (name "{t}" {eff()}) (number "{n}" {eff(1.0)}))' for n,t,x,y,a,k in p)+')'
    SYMS[name]=s+')'
def rows(a,y0=0,k=P):
    """[(编号, 名称) 或 None 空行] → 逐行排脚。"""
    r=[];y=y0
    for q in a:
        if q:r.append((q[0],q[1],y,q[2] if len(q)>2 else k))
        y+=1
    return r
def one(name,L,R_,T=(),B=(),h=5,top=None,bot=None,ref='U',cap='',k=P):
    L,R_=rows(L,0,k),rows(R_,0,k);e=max([q[2] for q in L+R_])
    msym(name,[(L,R_,[(n,t,x,q[0] if q else k) for n,t,x,*q in T],[(n,t,x,q[0] if q else k) for n,t,x,*q in B],h,-2 if top is None else top,e+2 if bot is None else bot,cap)],ref)
def chip(name,x,y,ref,N,unit=1,value=None,shape={}):
    """放芯片并按 N{脚: 网络} 引线。上下脚同一电源连成一条线，侧边相邻的同一电源也并成一条。"""
    p=put(name,x,y,ref,unit=unit,value=value,tx=TX[name,unit],dy=(-.9,0));sd=SIDE[name,unit];ends=collections.defaultdict(list);side=collections.defaultdict(list)
    for n,(a,b) in p.items():
        if n in sd:side[a].append((b,n,N[n]))
        else:ends[N[n],b].append(a)
    for a,v in side.items():
        v.sort();s='l' if a<x else 'r';e=a+(1 if s=='r' else -1);i=0
        while i<len(v):
            b,n,t=v[i];j=i
            if t in RAIL:
                while j+1<len(v) and v[j+1][2]==t:j+=1
            if j==i:net(t,a,b,s,shape.get(n,BI))
            else:
                for q in v[i:j+1]:w((a,q[0]),(e,q[0]))
                for q,q2 in zip(v[i:j],v[i+1:j+1]):w((e,q[0]),(e,q2[0]))
                put(t,e,v[j][0] if t=='GND' else v[i][0])
            i=j+1
    for (t,b),v in ends.items():
        v.sort()
        if t in(None,'NC'):
            for a in v:nc((a,b))
            continue
        for a,c in zip(v,v[1:]):w((a,b),(c,b))
        if t in RAIL:put(t,v[0] if len(v)<3 else v[len(v)//2],b)
        else:net(t,v[-1],b,'r')
    return p
SIDE={};TX={}
_ms=msym
def msym(name,units,ref='U'):
    _ms(name,units,ref)
    for i,u in enumerate(units,1):SIDE[name,i]={q[0] for q in u[0]+u[1]};TX[name,i]=(.8,u[5]-.5) if len(u[2])==1 else (-u[4],u[5]-(4.6 if u[2] else .55))
def hr(ref,x,y,a,b,ka=BI,kb=BI,lib='R',**kw):
    """横放两脚件，两端接 a、b。"""
    put(lib,x,y,ref,rot=90,tx=(0,-1.3),just='',**kw);net(a,x-1.5,y,'l',ka,.5);net(b,x+1.5,y,'r',kb,.5)
def up(ref,x,y,rail,t,k=BI,lib='R'):
    """上拉：上端电源，下端信号。"""
    put(rail,x,y) if rail in RAIL else net(rail,x,y,'r',BI,.5)
    vert(lib,x,y,ref,False);w((x,y+3),(x,y+4));net(t,x,y+4,'r',k,.5)
def dn(ref,x,y,t,k=BI,lib='R',**kw):
    """上端信号，下端接地。"""
    vert(lib,x,y,ref,**kw);net(t,x,y,'r',k,.5)
def caps(x,y,rail,refs,d=5.5,flag=False):
    for i,c in enumerate(refs):vert('C',x+d*i,y,c,tx=(1,0))
    if len(refs)>1:w((x,y),(x+d*(len(refs)-1),y))
    if rail in RAIL:put(rail,x,y)
    else:net(rail,x,y,'l',BI,.5)
    if flag:put('PWR_FLAG',x+d*(len(refs)-1),y)
R14=D
CPU={r['信号']:r['焊球'] for r in rd(D/'u1030-pins.csv')}
S31={r['信号']:r['模组焊盘'] for r in rd(D/'s31-pins.csv') if r['信号'] not in('STRAP','备用')}
SWP=collections.defaultdict(dict)
for r in rd(D.parents[1]/'design/switch-pins.csv'):SWP[r['位号']][r['脚']]=(r['名称'],re.split('，',r['网络'])[0])
# ================= 第三页：U1030 =================
SHEET=uid('sheet:control')
NETU={'cfg_sda':'PWR_SDA','sda':'PWR_SDA','scl':'PWR_SCL','core_ok':'CORE_OK_DRV','int_n':'PWR_INT','edge_vbus':'EDGE_VBUS_OK',**{f'jog_{a}[{i}]':b+'LRP'[i] for a,b in(('local','LOCAL_HMI_JOG_'),('edge','EDGE_HMI_JOG_'),('fpga','FPGA_HMI_JOG_'),('esp','JOG_')) for i in range(3)}}
unet=lambda s:NETU.get(s,s.upper())
IN=['vsys_ok','edge_5v_ok','dbg_vbus_ok','j2_vbus_ok',None,'pwr_flt_n','chg_n','host_flt_n','v5_pg',None,'pg_esp','pg_3v3','pg_core',None,'run_en','esp_en','pwr_key_n','dip2_n',None,'fpga_req','host_req','j2_id_n',None,'base_id_n','edge_otg_id','edge_vbus',None]+[f'jog_edge[{i}]' for i in range(3)]+[f'jog_local[{i}]' for i in range(3)]+[None,'cfg_scl','cfg_sda','scl','sda']
OUTS=['start_ok','en_f3v3','en_core','dis_f3v3','dis_esp',None,'host_en','j2_dis',None,'base_sel','core_ok',None,'otg_oe_n','j1_oe_n','dbg_oe_n','jtag_oe_n','pair_oe_n','screen_oe_n',None,'oled_vdd','oled_ldo_en','oled_rst_n',None,'ext5v_wake','int_n',None]+[f'jog_fpga[{i}]' for i in range(3)]+[f'jog_esp[{i}]' for i in range(3)]+[None,'led1','led2']
assert {s for s in IN+OUTS if s}==set(CPU)
XP={r[10]:r for r in csv.reader(open(D/'cpld/xo1200.csv',encoding='utf-8-sig')) if len(r)>10 and r[10].isdigit()};assert len(XP)==100
usedp=set(CPU.values());J_={'91':'TCK','90':'TMS','94':'TDI','95':'TDO'};free=[p for p in sorted(XP,key=int) if p not in usedp and p not in J_ and not re.match('VCC|GND',XP[p][1])]
io=lambda p:XP[p][1]
pw=lambda n:sorted((p for p in XP if XP[p][1]==n),key=int)
Lq=[(CPU[s],s,BI) if s else None for s in IN];Rq=[(CPU[s],s,BI) if s else None for s in OUTS]+[None]+[(p,t,P) for p,t in J_.items()]
f1,f2=free[:len(free)//2],free[len(free)//2:];n0=max(len(Lq),len(Rq))+1
Lq+=[None]*(n0-len(Lq))+[(p,io(p)+('/'+XP[p][3] if XP[p][3] not in('-','') else ''),P) for p in f1];Rq+=[None]*(n0-len(Rq))+[(p,io(p)+('/'+XP[p][3] if XP[p][3] not in('-','') else ''),P) for p in f2]
Tq=[(p,XP[p][1],-9+1.5*i,PI) for i,p in enumerate(pw('VCC')+pw('VCCIO0')+pw('VCCIO1')+pw('VCCIO2')+pw('VCCIO3'))];Bq=[(p,'GND',-7+2*i,PI) for i,p in enumerate(pw('GND'))]
one('LCMXO2-1200HC-TG100',Lq,Rq,Tq,Bq,h=11,top=-6,bot=n0+max(len(f1),len(f2))+3)
N={CPU[s]:unet(s) for s in CPU}|{p:'CPLD_'+t for p,t in J_.items()}|{p:'NC' for p in free}|{p:'AON_3V3' for p in XP if XP[p][1].startswith('VCC')}|{p:'GND' for p in pw('GND')}
box(4,4,82,80,'1　U1030 时序与选路','引脚表见 u1030-pins.csv。配置专用脚都悬空，按出厂默认使用')
chip('LCMXO2-1200HC-TG100',43,20,'U1030',N,value='LCMXO2-1200HC-4TG100I')
box(86,4,150,16,'2　U1030 去耦','常供 3.3 V')
caps(90,9,'AON_3V3',['C1240','C1241','C1471','C1472','C1473','C1474','C1475'],8)
box(86,19,150,38,'3　开机与门','PWR 键未按下且 START_OK 为高时，RUN_EN 才为高。U1030 空白时由 R1274 保证能开机')
ic('74LVC1G08',[('1','A',-2,I),('2','B',2,I)],[('4','Y',0,O)],[('5','VCC',0,PI)],[('3','GND',0,PI)],-4,4,3)
u=put('74LVC1G08',122,29,'U1040',tx=(.8,-4.5),dy=(-.9,0));put('AON_3V3',122,23);gnd(122,35)
net('PWR_KEY_N',117,27,'l','input');net('START_OK',117,31,'l','input');net('RUN_EN',127,29,'r','output')
up('R1250',90,24,'AON_3V3','PWR_KEY_N');up('R1274',100,24,'AON_3V3','START_OK');caps(142,25,'AON_3V3',['C1440'])
box(86,40,150,58,'4　烧录口','I²C 时钟经拨码第 1 位接入，地址 0x40。JTAG 引到测试焊盘备用')
up('R1443',91,45,'ESP_3V3','CFG_SCL')
for i,(k,t) in enumerate((('TD16','CPLD_TCK'),('TD17','CPLD_TMS'),('TD18','CPLD_TDI'),('TD19','CPLD_TDO'),('TD20','GND'))):
    put('PAD',106+8*i,45,k,tx=(-1,-1.1),value=['TCK','TMS','TDI','TDO','GND'][i])
    if t=='GND':gnd(106+8*i,46)
    else:net(t,106+8*i,46,'r',BI,.5)
dn('R1431',106,50,'CPLD_TCK')
box(86,61,150,78,'5　电源灯','按住 PWR 键时 RUN_EN 变低，灯灭')
put('VSYS',110,65);vert('R',110,65,'R4071',False);put('LED',110,69.5,'D5',tx=(1.6,0));put('NMOS',109,73,'Q1250',tx=(2.4,0));gnd(110,75);net('RUN_EN',107,73,'l','input')
page('control','U1030 控制','400 256')
# ================= 第四页：USB =================
SHEET=uid('sheet:usb')
box(4,4,70,46,'1　调试 USB-C','只作设备。5 V 送金手指与调试口选择电路，CC 各接 5.1 kΩ 下拉')
usbc=lambda n:one(n,[('A6','D+'),('B6','D+'),('A7','D−'),('B7','D−'),None,('A5','CC1'),('B5','CC2'),None,('A8','SBU1'),('B8','SBU2')],[],[('A4','VBUS',-3),('A9','VBUS',-1),('B4','VBUS',1),('B9','VBUS',3)],[('A1','GND',-4),('A12','GND',-2.5),('B1','GND',-1),('B12','GND',.5),('SH','SHIELD',3)],h=5,ref='J',bot=14)
usbc('USB_C_16P')
def jack(x,y,ref,dp,dm,c1,c2,vb,cap):
    p=chip('USB_C_16P',x,y,ref,{'A6':dp,'B6':dp,'A7':dm,'B7':dm,'A5':c1,'B5':c2,'A8':'NC','B8':'NC',**{k:vb for k in('A4','A9','B4','B9')},**{k:'GND' for k in('A1','A12','B1','B12','SH')}},value=cap)
jack(24,14,'J1','J1_DP','J1_DM','J1_CC1','J1_CC2','DBG_5V','调试')
one('TPD2EUSB30',[('1','D1'),('2','D2')],[],[],[('3','GND',0)],h=2.5,ref='D',top=-1.5,bot=2.5)
one('TPD2E2U06',[('3','IO1'),('5','IO2'),('1','NC'),('2','NC')],[],[],[('4','GND',0)],h=2.5,ref='D',top=-1.5,bot=4.5)
def esd(ref,x,y,a,b):chip('TPD2EUSB30',x,y,ref,{'1':a,'2':b,'3':'GND'},value='TPD2EUSB30')
def esdc(ref,x,y,a,b):chip('TPD2E2U06',x,y,ref,{'3':a,'5':b,'1':'NC','2':'NC','4':'GND'},value='TPD2E2U06')
esd('D3000',49,13,'J1_DP','J1_DM');esdc('D1090',64,13,'J1_CC1','J1_CC2');dn('R1441',45,25,'J1_CC1');dn('R1442',58,25,'J1_CC2')
one('TS3USB30E',[('3','D+'),('5','D−'),None,('10','S'),None,('8','~{OE}')],[('1','D1+'),('7','D1−'),None,('2','D2+'),('6','D2−')],[('9','VCC',0,PI)],[('4','GND',0,PI)],h=4)
sw=lambda k:{n:v[1] for n,v in SWP[k].items()}
def usw(ref,x,y):chip('TS3USB30E',x,y,ref,sw(ref),value='TS3USB30E')
usw('U149',28,36)
hr('R3011',52,35,'USB_SERIAL_DP','USB_FS_DP');hr('R3010',52,38,'USB_SERIAL_DM','USB_FS_DM')
dn('R149',47,41,'J1_OE_N');caps(60,41,'AON_3V3',['C149'])
box(74,4,150,46,'2　OTG USB-C','可作主机或设备，不从此口取电。U105 识别角色，U1022 判断 VBUS 是否在 4.48～5.45 V')
jack(94,14,'J2','LOCAL_USB_DP','LOCAL_USB_DM','J2_CC1','J2_CC2','J2_VBUS','OTG')
esd('D3001',119,13,'LOCAL_USB_DP','LOCAL_USB_DM');esdc('D1096',136,13,'J2_CC1','J2_CC2')
usw('U130',98,36);hr('R3013',123,35,'USB_DP','USB_HS_DP');hr('R3012',123,38,'USB_DM','USB_HS_DM')
dn('R130',118,41,'OTG_OE_N');caps(136,41,'AON_3V3',['C130'])
box(4,49,70,72,'3　OTG 口角色识别','PORT、ADDR 悬空：双角色、引脚模式。插入从设备时 J2_ID_N 变低')
one('TUSB320LI',[('1','CC1'),('2','CC2'),None,('4','VBUS_DET'),None,('3','PORT'),('5','ADDR'),('11','~{EN}')],[('9','ID'),None,None,('6','OUT3'),('7','OUT1'),('8','OUT2')],[('12','VDD',0,PI)],[('10','GND',0,PI)],h=5)
chip('TUSB320LI',34,58,'U105',{'1':'J2_CC1','2':'J2_CC2','4':'J2_VBDET','3':'NC','5':'NC','11':'J2_CCEN_N','9':'J2_ID_N','6':'NC','7':'NC','8':'NC','12':'AON_3V3','10':'GND'},value='TUSB320LI')
hr('R1096',13,56,'J2_VBUS','J2_VBDET');dn('R1101',9,63,'J2_CCEN_N');up('R1100',50,55,'AON_3V3','J2_ID_N');caps(62,58,'AON_3V3',['C1096'])
box(74,49,150,72,'4　OTG 口电压监测','输出上拉 10 kΩ 到常供 3.3 V')
x,y=106,61
net('J2_VBUS',x-10,y-6,'l','input');vert('R',x-10,y-6,'R1220',False);vert('R',x-10,y-3,'R1221',False);vert('R',x-10,y,'R1222');w((x-10,y-3),(x-6,y-3));w((x-10,y),(x-6,y))
put('TPS3701',x,y,'U1022',tx=(-3.9,-6));put('AON_3V3',x,y-7);w((x,y-7),(x+8,y-7));vert('C',x+8,y-7,'C1220',tx=(1,0));gnd(x,y+4)
w((x+6,y-3),(x+7,y-3),(x+7,y),(x+6,y));w((x+7,y),(x+16,y));put('AON_3V3',x+16,y-3);vert('R',x+16,y-3,'R1223',False);net('J2_VBUS_OK',x+16,y,'r','output')
page('usb','USB 口','400 236')
# ================= 第五页：S31 =================
SHEET=uid('sheet:s31')
U2N={r['module_pin']:r['gpio'] for r in rd(D.parent/'08-audit/u2.csv')}
NG31={v:k for k,v in S31.items()}
def s31net(p):
    k=NG31.get(p)
    if p in('1','40','41','62','64'):return 'GND'
    return {'2':'ESP_3V3','3':'ESP_EN','54':'USB_HS_DM','55':'USB_HS_DP','13':'USB_FS_DM','14':'USB_FS_DP','22':'ESP_IO37','26':'ESP_IO60','36':'ESP_RXD0','37':'ESP_TXD0','56':'AIN1_ADC','57':'AIN0_ADC'}.get(p) or (None if k is None else 'ESP_'+k if k[:4]=='PAR_' or re.fullmatch(r'EXT\d',k) else k)
pn=lambda p:(p,{'3':'EN','54':'USB_D−','55':'USB_D+','63':'ANT2'}.get(p) or 'IO'+U2N[p],BI)
A_=['3','26','27','21','22',None,'37','36',None,'13','14','54','55',None,'10','11','9','8',None]+[S31[k] for k in('FPGA_REQ','HOST_REQ','V5_REQ','CLK_STOP','CHG_STOP')]+['30',None]+[S31[k] for k in('JOG_L','JOG_R','JOG_P')]+[None]+[S31[k] for k in('DIP3','DIP4','LED3','LED4')]+['63']
B_=[S31['PAR_D%d'%i] for i in range(8)]+[S31['PAR_CLK'],S31['PAR_VALID'],None]+[S31['ESP_JTAG_'+k] for k in('TCK','TMS','TDI','TDO')]+[None,S31['OLED_SCL'],S31['OLED_SDA'],None]+[S31['EXT%d'%i] for i in range(5)]+[None]+[S31['TF_'+k] for k in('D0','D1','D2','D3','CLK','CMD')]+[None,'57','56']
one('ESP32-S31-WROOM-1U',[p and pn(p) for p in A_],[p and pn(p) for p in B_],[('2','3V3',0,PI)],[(p,'GND',-4+2*i,PI) for i,p in enumerate(('1','40','41','62','64'))],h=8,bot=38)
assert set(p for p in A_+B_ if p)|{'1','2','40','41','62','64'}==set(U2N)
box(4,4,72,60,'1　ESP32-S31 模组','IO36 决定内部存储电压，模组内已上拉，不外接。IO44 备用。天线走模组自带的插座 ANT1')
chip('ESP32-S31-WROOM-1U',38,14,'U2',{p:s31net(p) for p in U2N},value='WROOM-1U-N16R16V')
sym('EXT_PART',[],rect(-1.5,-1,1.5,1)+line((-1.5,-1),(1.5,1)),'X');put('EXT_PART',63,50,'ANT3000',tx=(-2,2.2),value='2.4 GHz 天线')
caps(56,10,'ESP_3V3',['C3000','C3001'],6)
box(4,63,72,87,'2　复位、启动与串口','按住 BOOT 再按 RESET 进入下载模式。R4233 限制 C3002 的放电电流')
for i,(k,n) in enumerate((('R3000','ESP_EN'),('R3001','ESP_IO60'),('R3002','ESP_BOOT_N'),('R3003','ESP_IO37'),('R3005','ESP_RXD0'),('R3004','DIP3'))):up(k,8+10*i,69,'ESP_3V3',n)
dn('C3002',9,79,'ESP_EN',lib='C',tx=(1,0));hr('R4233',28,80,'ESP_EN','ESP_EN_SW');hr('R3006',51,79,'ESP_TXD0','UART0_TX');hr('R3007',51,83,'ESP_RXD0','UART0_RX')
one('SN74CBTLV3257',[('2','1A'),None,None,('5','2A'),None,None,('7','3A'),None,None,('10','4A'),None,('15','S'),None,('13','~{OE}')],[('16','1B1'),('1','1B2'),None,('3','2B1'),('4','2B2'),None,('9','3B1'),('8','3B2'),None,('12','4B1'),('11','4B2')],[('14','VCC',0,PI)],[('6','GND',0,PI)],h=4)
def mx(ref,x,y,note=''):chip('SN74CBTLV3257',x,y,ref,sw(ref),value='SN74CBTLV3257');caps(x+13,y-4,'AON_3V3',['C'+ref[1:]])
box(76,4,216,33,'3　本机与底板选路','BASE_SEL 低：接本机；高：接底板。OE 为高时两边都断开，由 4.7 kΩ 上拉保证上电断开')
for i,(k,rr,n) in enumerate((('U135','R135','DBG_OE_N'),('U136','R136','JTAG_OE_N'),('U133','R133','SCREEN_OE_N'))):mx(k,96+46*i,13);up(rr,116+46*i,24,'AON_3V3',n)
box(76,36,216,65,'4　片间 PARLIO 隔离','FPGA 断电时断开，避免倒灌。U142 第 3 通道不用')
for i,k in enumerate(('U140','U141','U142')):mx(k,96+46*i,45)
up('R140',116,56,'AON_3V3','PAIR_OE_N')
box(76,68,112,87,'5　扩展 GPIO','串 33 Ω 后到金手指')
for i in range(5):hr(f'R145{1+i}',94,73+3*i,f'ESP_EXT{i}',f'EDGE_EXT{i}')
box(116,68,216,100,'6　TF 卡','卡检测触点不用，由程序探卡。静电保护靠近卡座')
Q=('D0','D1','D2','D3','CLK','CMD')
for i,k in enumerate(Q):hr(f'R302{i}',130,74+3*i,'TF_'+k,'SD_'+k)
one('microSD',[('7','DAT0'),('8','DAT1'),('1','DAT2'),('2','DAT3'),('5','CLK'),('3','CMD'),None,('9','DET_B'),('10','DET_A')],[],[('4','VDD',0,PI)],[('6','VSS',-1,PI),('SH','SHIELD',1)],h=5,ref='J',bot=11)
chip('microSD',205,76,'J3',{'7':'SD_D0','8':'SD_D1','1':'SD_D2','2':'SD_D3','5':'SD_CLK','3':'SD_CMD','9':'NC','10':'NC','4':'TF_3V3','6':'GND','SH':'GND'},value='DM3AT-SF-PEJM5')
for i,(k,n) in enumerate((('R3030','SD_D0'),('R3031','SD_D1'),('R3032','SD_D2'),('R3033','SD_D3'),('R3035','SD_CMD'))):up(k,144+9*i,74,'TF_3V3',n)
for i,(k,a,b) in enumerate((('D3020','SD_D0','SD_D1'),('D3021','SD_D2','SD_D3'),('D3022','SD_CLK','SD_CMD'))):esd(k,150+17*i,87,a,b)
caps(197,94,'TF_3V3',['C3020','C3021'],6)
page('s31','S31、选路与 TF 卡','566 304')
# ================= 第六页：FPGA =================
SHEET=uid('sheet:fpga')
FQ=rd(D.parents[1]/'design/fpga-pins.csv')
def fnet(r):
    s,k,p=r['信号'],r['类别'],r['PIO']
    if k=='POWER':return 'GND' if p=='GND' else 'FPGA_1V1' if p=='VCC' else 'FPGA_VCCAUX' if p=='VCCAUX' else 'FPGA_3V3'
    if k=='空闲':return 'NC'
    return 'FPGA_'+s if k=='PARLIO' else {'拨轮左':'FPGA_HMI_JOG_L','拨轮右':'FPGA_HMI_JOG_R','拨轮按':'FPGA_HMI_JOG_P'}.get(s,s)
FN={r['球']:fnet(r) for r in FQ};FI={r['球']:r for r in FQ}
nat=lambda s:[int(q) if q.isdigit() else q for q in re.split(r'(\d+)',s)]
def fpin(b):r=FI[b];x=r['复用'].split('/')[0];return (b,r['PIO']+('/'+x if x and x!=r['PIO'] else ''),BI)
UN=[]
for bk in '0123678':
    v=sorted((r['球'] for r in FQ if r['类别']!='POWER' and (r['Bank']==bk or bk=='8' and r['Bank']=='40')),key=lambda b:nat(FI[b]['PIO']))
    a=[b for b in v if FI[b]['类别'] in('EDGE','CONFIG')];c=[b for b in v if b not in a];c.sort(key=lambda b:(FI[b]['类别'],nat(FN[b])))
    if bk=='6':a,c=v[:16],v[16:]
    c2=[]
    for b in c:
        if c2 and FI[c2[-1]]['类别']!=FI[b]['类别']:c2.append(None)
        c2.append(b)
    UN.append((rows([fpin(b) for b in a]),rows([b and fpin(b) for b in c2]),[],[],9,-2,max(len(a),len(c2))+1,'Bank '+bk))
pb=lambda n:sorted((r['球'] for r in FQ if r['PIO']==n),key=nat)
vio=[b for n in '0123678' for b in pb('VCCIO'+n)];gb=pb('GND')
UN.append((rows([(b,'VCC',PI) for b in pb('VCC')]+[None,None]+[(b,'VCCAUX',PI) for b in pb('VCCAUX')]+[None,None]+[(b,FI[b]['PIO'],PI) for b in vio]),rows([(b,'GND',PI) for b in gb]),[],[],6,-2,len(gb)+1,'电源'))
msym('LFE5U-25F-BG256',UN)
box(4,4,226,66,'1　FPGA　LFE5U-25F-7BG256I','引脚表见 fpga-pins.csv。各 Bank 都是 3.3 V')
for i in range(8):chip('LFE5U-25F-BG256',(24,66,108,150,24,66,108,196)[i],(13,13,13,13,42,42,42,13)[i],'U1',FN,unit=i+1,value='LFE5U-25F')
box(4,69,226,103,'2　FPGA 去耦','每个电源球一颗 100 nF，每组另加 10 µF。VCCAUX 经磁珠从 2.5 V 取电')
CR=lambda n:[k for k in sorted(BOM) if re.match(r'C20[0-2]\d$',k) and BOM[k]['role'].split()[1]==n]
c1,c2,c3=CR('VCC'),CR('VCCAUX'),[k for n in '0123678' for k in CR('VCCIO'+n)];assert len(c1+c2+c3)==21
caps(9,76,'FPGA_1V1',c1+['C2050','C2051','C2052'],6);caps(98,76,'FPGA_VCCAUX',c2+['C2053'],6,True);put('R',80,76,'FB2000',rot=90,tx=(0,-1.3),just='');net('FPGA_2V5',78.5,76,'l',BI,4);net('FPGA_VCCAUX',81.5,76,'r',BI,.5)
caps(9,84,'FPGA_3V3',c3+['C2054','C2055','C2056','C2057','C2058','C2059','C2060'],6)
box(4,106,80,140,'3　配置与 JTAG','CFG = 010，上电从 Flash 加载。DONE 用 1 kΩ 上拉，兼蓝灯限流')
for i,(k,n) in enumerate((('R2000','FPGA_PROGRAM_N'),('R2001','FPGA_INIT_N'),('R2002','FPGA_DONE'),('R2008','FPGA_CFG1'),('R2003','FPGA_TDI'),('R2004','FPGA_TMS'),('R2005','FPGA_TDO'))):up(k,8+12*(i%6),112+11*(i//6),'FPGA_3V3',n)
for i,(k,n) in enumerate((('R2006','FPGA_TCK'),('R2007','FPGA_CFG2'),('R2009','FPGA_CFG0'))):dn(k,24+14*i,125,n)
box(84,106,150,141,'4　配置 Flash　16 MB','四线启动前要先把 QE 位写 1')
one('SPI_FLASH',[('1','~{CS}'),('6','CLK'),None,('5','DI/IO0'),('2','DO/IO1'),('3','~{WP}/IO2'),('7','~{HOLD}/IO3')],[],[('8','VCC',0,PI)],[('4','GND',-1,PI),('9','EP',1)],h=5,bot=10)
chip('SPI_FLASH',106,115,'U4',{'1':'FLASH_CS_N','6':'FLASH_CLK_U4','5':'FLASH_IO0','2':'FLASH_IO1','3':'FLASH_IO2','7':'FLASH_IO3','8':'FPGA_3V3','4':'GND','9':'GND'},value='GD25Q128EYIGR')
hr('R2016',134,113,'FLASH_CLK','FLASH_CLK_U4');caps(121,118,'FPGA_3V3',['C2061'])
for i,(k,n) in enumerate((('R2010','FLASH_CS_N'),('R2011','FLASH_CLK'),('R2012','FLASH_IO0'),('R2013','FLASH_IO1'),('R2014','FLASH_IO2'),('R2015','FLASH_IO3'))):up(k,88+10*i,133,'FPGA_3V3',n)
box(154,106,226,140,'5　50 MHz 时钟','S31 把 CLK_STOP 拉低时停振')
one('OSC4',[('1','OE')],[('3','OUT')],[('4','VCC',0,PI)],[('2','GND',0,PI)],h=4,ref='X',top=-3,bot=3)
chip('OSC4',182,117,'X1',{'1':'CLK_STOP','3':'CLK_50M_X1','4':'FPGA_3V3','2':'GND'},value='50 MHz');hr('R2021',208,117,'CLK_50M_X1','CLK_50M');up('R2020',162,112,'FPGA_3V3','CLK_STOP');caps(162,126,'FPGA_3V3',['C2064'])
box(4,143,226,185,'6　SDRAM　32 MB','配置期间 CKE 拉低，CS、DQM 拉高，防止误写')
SD=rd(D.parents[1]/'fpga/sdram_pins.csv');SB={r['pin']:r['ball'] for r in SD if r['role']=='SDRAM'}
def sball(q):return (SB[q],{'CAS':'~{CAS}','RAS':'~{RAS}','WE':'~{WE}','CS':'~{CS}'}.get(q,q),BI)
v1=[r['ball'] for r in SD if r['signal']=='FPGA_3V3'];g1=[r['ball'] for r in SD if r['signal']=='GND'];nm={r['ball']:r['pin'] for r in SD}
one('SDRAM_x16_BGA54',[sball('A%d'%i) for i in range(13)]+[None,sball('BA0'),sball('BA1'),None]+[sball(q) for q in('CLK','CKE','CS','RAS','CAS','WE')],[sball('DQ%d'%i) for i in range(16)]+[None,sball('DQML'),sball('DQMH'),None,('E2','NC')],[(b,nm[b],-6+2*i,PI) for i,b in enumerate(v1)],[(b,nm[b],-6+2*i,PI) for i,b in enumerate(g1)],h=8,bot=26)
SN={r['ball']:r['signal'] or 'NC' for r in SD};SN[SB['CLK']]='SDRAM_CLK_U3'
chip('SDRAM_x16_BGA54',34,154,'U3',SN,value='W9825G6KB-6')
hr('R2030',78,152,'SDRAM_CLK','SDRAM_CLK_U3');dn('R2031',70,160,'SDRAM_CKE')
for i,(k,n) in enumerate((('R2032','SDRAM_CS_N'),('R2033','SDRAM_DQM0'),('R2034','SDRAM_DQM1'))):up(k,98+14*i,152,'FPGA_3V3',n)
caps(98,163,'FPGA_3V3',[f'C207{i}' for i in range(8)],7)
page('fpga','FPGA 与存储','594 520')
# ================= 第七页：屏幕、按键、灯、模拟 =================
SHEET=uid('sheet:hmi')
box(4,4,120,42,'1　0.32 寸 OLED','C18723006，14 脚排线焊接。逻辑与驱动电源由 U1030 同开同关')
JN={'1':'OLED_C2P','2':'OLED_C2N','3':'OLED_C1P','4':'OLED_C1N','5':'OLED_VBAT','6':'NC','7':'GND','8':'OLED_VDD','9':'OLED_RST_N','10':'LOCAL_OLED_SCL','11':'LOCAL_OLED_SDA','12':'OLED_IREF','13':'OLED_VCOMH','14':'OLED_VCC'}
one('OLED_FPC14',[],[(str(i+1),q) for i,q in enumerate(('C2P','C2N','C1P','C1N','VBAT','VBREF','VSS','VDD','RES#','SCL','SDA','IREF','VCOMH','VCC'))],h=4,ref='J')
def jf():
    p=put('OLED_FPC14',14,13,'JF',tx=(-4,-3.4),value='排线焊盘')
    for n,(a,b) in p.items():
        if n=='7':w((a,b),(a+13,b));gnd(a+13,b)
        else:net(JN[n],a,b,'r')
jf();put('EXT_PART',12,34,'DS1',tx=(2.2,0),value='0.32 寸 OLED 屏')
hr('C3040',50,12,'OLED_C2P','OLED_C2N',lib='C');hr('C3041',50,17,'OLED_C1P','OLED_C1N',lib='C')
one('LP5907',[('4','IN',PI),None,('3','EN',I)],[('1','OUT',PO)],[],[('2','GND',-1,PI),('5','EP',1)],h=4)
chip('LP5907',88,13,'U3060',{'4':'V5_BUF','3':'OLED_LDO_EN','1':'OLED_VBAT','2':'GND','5':'GND'},value='LP5907-4.0')
caps(64,14,'V5_BUF',['C3060']);
for i,(k,n) in enumerate((('C3044','OLED_VBAT'),('C3045','OLED_VDD'),('C3046','OLED_VCOMH'),('C3047','OLED_VCC'),('R3042','OLED_IREF'))):dn(k,44+14*i,24,n,lib='C' if k[0]=='C' else 'R',**({'tx':(1,0)} if k[0]=='C' else {}))
up('R3040',44,32,'OLED_VDD','LOCAL_OLED_SCL');up('R3041',60,32,'OLED_VDD','LOCAL_OLED_SDA');esd('D3040',92,34,'LOCAL_OLED_SCL','LOCAL_OLED_SDA')
box(124,4,216,42,'2　拨码、按键与拨轮','拨码 1 烧录口开关，2 开机方式，3～4 归 S31，5～8 归 FPGA。拨到 ON 为低')
one('DIP8',[(str(i+1),str(i+1)) for i in range(8)],[(str(16-i),'ON') for i in range(8)],h=3,ref='SW')
chip('DIP8',148,13,'SW1',{'1':'PWR_SCL','16':'CFG_SCL','2':'DIP2_N','3':'DIP3','4':'DIP4',**{str(i):f'DIP{i}' for i in range(5,9)},**{str(i):'GND' for i in range(9,16)}},value='8 位拨码')
one('JOG3',[('1','左'),('2','右'),('T','按下')],[('C','公共'),None,('MP','壳')],h=4,ref='SW')
chip('JOG3',194,13,'SW5',{'1':'LOCAL_HMI_JOG_L','2':'LOCAL_HMI_JOG_R','T':'LOCAL_HMI_JOG_P','C':'GND','MP':'GND'},value='SLLB510100')
sym('BTN',[('1','',-2,0,0,1,P),('2','',2,0,180,1,P)],circ(-.8,0,.2)+circ(.8,0,.2)+line((-1,-.7),(1,-.7))+line((0,-.7),(0,-1.2)),'SW',False,nums=False)
for i,(k,n,v) in enumerate((('SW6','PWR_KEY_N','PWR'),('SW7','LOCAL_ESP_BOOT_N','BOOT'),('SW8','LOCAL_ESP_EN','RESET'))):
    yy=27+5*i;put('BTN',176,yy,k,tx=(-1,-2.2),dy=(-.8,.1),value=v);net(n,174,yy,'l');net('GND',178,yy,'r')
box(4,45,120,72,'3　灯','白灯由芯片脚直接点亮，同时送到金手指。底板无电时不得从这些脚吸电流')
for i in range(8):
    xx=9+11*i;net(f'LED{i+1}',xx,51,'r',BI,.5);vert('R',xx,51,f'R405{i}',False);put('LED',xx,55.5,f'D{10+i}',tx=(1.6,0),value='白');gnd(xx,57)
net('FPGA_DONE',100,51,'r',BI,.5);put('LED',100,52.5,'D6',tx=(1.6,0),value='蓝 DONE');gnd(100,54)
box(124,45,216,72,'4　模拟输入','两路 0～3.3 V。10 kΩ 与 13.7 kΩ 分压，钳位到 3.3 V 和地，1 kΩ 与 2.2 nF 滤波')
sym('ESD1',two(),line((-.6,-.7),(.6,-.7),(0,0),(-.6,-.7),fill='outline')+line((-.6,.7),(.6,.7),(0,0),(-.6,.7),fill='outline')+line((-.7,0),(.7,0)),'D',False,nums=False)
sym('BAV199',[('2','K',0,-2,270,1,P),('1','A',0,2,90,1,P),('3','',-1.5,0,0,1.5,P)],line((-.5,-.2),(.5,-.2),(0,-.9),(-.5,-.2),fill='outline')+line((-.5,-.9),(.5,-.9))+line((-.5,.9),(.5,.9),(0,.2),(-.5,.9),fill='outline')+line((-.5,.2),(.5,.2))+line((0,-1),(0,1)),'D',False)
for i in range(2):
    x0,yy=126+46*i,55;net(f'AIN{i}',x0+6,yy,'l');w((x0+6,yy),(x0+16.5,yy));put('PAD',x0+8,yy-1,f'TP{1+i}',tx=(.7,-.3),value=f'AIN{i}');vert('ESD1',x0+12,yy,f'D200{i}',tx=(.9,0),value='TPD1E10B09')
    put('R',x0+18,yy,f'R210{i}',rot=90,tx=(0,-1.3),just='');w((x0+19.5,yy),(x0+30.5,yy));vert('R',x0+22,yy,f'R211{i}');put('BAV199',x0+28.5,yy+5,f'D201{i}',tx=(1,0));w((x0+27,yy),(x0+27,yy+5));put('ESP_3V3',x0+28.5,yy+3);gnd(x0+28.5,yy+7)
    put('R',x0+32,yy,f'R213{i}',rot=90,tx=(0,-1.3),just='');w((x0+33.5,yy),(x0+38,yy));vert('C',x0+36,yy,f'C211{i}',tx=(1,0));net(f'AIN{i}_ADC',x0+38,yy,'r',BI,.5)
box(4,75,120,92,'5　测试焊盘','只用于测量，不对外供电')
TDN=['VSYS','V5_BUF','AON_3V3','ESP_3V3','FPGA_3V3','FPGA_2V5','FPGA_1V1','GND','FPGA_PROGRAM_N','FPGA_INIT_N','FPGA_DONE','GND','LOCAL_UART0_TX','LOCAL_UART0_RX','GND']
for i,n in enumerate(TDN):
    xx,yy=(10+14*i,82) if i<8 else (10+15*(i-8),88)
    put('PAD',xx,yy,f'TD{i+1}',tx=(.8,-.2),value=' ')
    if n=='GND':gnd(xx,yy+1)
    elif n in RAIL:w((xx,yy+1),(xx-3,yy+1),(xx-3,yy));put(n,xx-3,yy)
    else:net(n,xx,yy+1,'r',BI,.5)
page('hmi','屏幕、按键、灯与模拟输入','566 286')
# ================= 第八页：金手指 =================
SHEET=uid('sheet:edge')
ED=rd(D/'edge.csv')
def enet(r):
    s,g=r['signal'],r['group']
    if g in('S31_MUX','JTAG','HMI'):return {'OTG_ID':'EDGE_OTG_ID','VBUS_VALID':'EDGE_VBUS_OK'}.get(s,'EDGE_'+s)
    return s
EN={r['pin']:enet(r) for r in ED};EG={r['pin']:r for r in ED};gp=lambda *g:[r['pin'] for r in ED if r['group'] in g]
v5=[p for p in EN if EN[p]=='EDGE_5V'];gg=[p for p in EN if EN[p]=='GND'];ct=gp('ID','S31_MUX','JTAG','HMI');c4=gp('LED','ADC','NC');ff=sorted(gp('FPGA'),key=lambda p:(EN[p][5:7],int(p)))
eu=lambda a,b,cap,h=6:(rows([p and (p,EG[p]['signal'],P) for p in a]),rows([p and (p,EG[p]['signal'],P) for p in b]),[],[],h,-2,max(len(a),len(b))+1,cap)
fl=[p for p in ff if EN[p][5:7]=='PL'];fr=[p for p in ff if EN[p][5:7]!='PL']
msym('JK14_EDGE260',[eu(v5+[None,None]+gg[:42],gg[42:],'5 V 与地'),eu(ct,c4,'S31、JTAG、灯、模拟'),eu(fl[:29],fl[29:],'FPGA 左侧 Bank 6、7'),eu(fr[:33],fr[33:],'FPGA 上侧与右侧 Bank 0～3')],'J')
box(4,4,150,66,'1　260 触点金手指','外形同 DDR4 SO-DIMM，电气自定义，严禁插入电脑内存槽。触点表见 edge.csv')
for i,xx in enumerate((20,56,92,128)):chip('JK14_EDGE260',xx,13,'J7',EN,unit=i+1,value='自定义 260 触点')
box(4,69,150,84,'2　底板识别与供电有效信号','BASE_ID_N 由底板接地。CORE_OK 为低时底板停止驱动')
up('R4080',14,75,'AON_3V3','BASE_ID_N');hr('R1428',56,78,'CORE_OK_DRV','CORE_OK')
page('edge','金手指','400 260')
def pads2(mod,pre):
    L=rd(R14.parent/'04-layout/lands.csv');q=[r for r in L if r['ref'] in('U130','U133')]
    for k,n,W_,H_ in(('U130','TI_RSW0010A',1.4,1.8),('U133','TI_RSV0016A',1.8,2.6)):
        v=[r for r in q if r['ref']==k];cx={'U130':43.72,'U133':6.0}[k];cy={'U130':41.48,'U133':9.88}[k];mod(n,W_,H_,W_/2+.45,H_/2+.45,[(r['pin'],round(float(r['x_mm'])-cx,3),round(float(r['y_mm'])-cy,3),float(r['width']),float(r['depth'])) for r in v],'焊盘取自已核对的 04-layout/lands.csv')
    mod('TI_DPY0002A',1,.6,.75,.5,[('1',-.35,0,.3,.5),('2',.35,0,.3,.5)],'TI DPY0002A，tpd1e10b09.pdf 第 19 页')
    (pre/'TestPad_D1.3mm.kicad_mod').write_text('(footprint "TestPad_D1.3mm" (version 20240108) (generator "sch14") (layer "F.Cu") (descr "圆形测试焊盘 1.3 mm") (attr smd exclude_from_pos_files exclude_from_bom) (fp_text reference "REF**" (at 0 -1.4) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12)))) (fp_text value "TestPad_D1.3mm" (at 0 1.6) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12)))) (fp_circle (center 0 0) (end .8 0) (stroke (width .05) (type solid)) (fill no) (layer "F.CrtYd")) (pad "1" smd circle (at 0 0) (size 1.3 1.3) (layers "F.Cu" "F.Mask")))\n')
    def fpt(n,cx,cy,v,W_,H_,d,layers=lambda r:'"F.Cu" "F.Paste" "F.Mask"',y0=None):
        q=' '.join(f'(pad "{r["pin"]}" {"smd" if r["ref"]!="J7" else "connect"} rect (at {f(float(r["x_mm"])-cx)} {f(cy-float(r["y_mm"]))}) (size {r["width"]} {r["depth"]}) (layers {layers(r)}))' for r in v)
        a,b,c_,e=(-W_/2,-H_/2,W_/2,H_/2) if y0 is None else y0
        (pre/f'{n}.kicad_mod').write_text(f'(footprint "{n}" (version 20240108) (generator "sch14") (layer "F.Cu") (descr "{d}") (attr smd) (fp_text reference "REF**" (at 0 {f(b-1.4)}) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12)))) (fp_text value "{n}" (at 0 {f(e+1.4)}) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12)))) (fp_rect (start {f(a)} {f(b)}) (end {f(c_)} {f(e)}) (stroke (width .1) (type solid)) (fill no) (layer "F.Fab")) (fp_rect (start {f(a-.5)} {f(b-.5)}) (end {f(c_+.5)} {f(e+.5)}) (stroke (width .05) (type solid)) (fill no) (layer "F.CrtYd")) {q})\n')
    fpt('ESP32-S31-WROOM-1U',55.25,33.55,[r for r in L if r['ref']=='U2'],18,20.5,'焊盘取自已核对的 04-layout/lands.csv')
    fpt('JK14_Edge260',34.8,0,[r for r in L if r['ref']=='J7'],69.6,3,'金手指，原点为板底边中点。奇数脚在正面，偶数脚在背面',lambda r:'"F.Cu" "F.Mask"' if r['face']=='F' else '"B.Cu" "B.Mask"',(-34.8,-3,34.8,0))
    fpt('OLED_FPC14_P0.62',0,0,[dict(ref='JF',pin=str(i+1),x_mm=-4.03+.62*i,y_mm=0,width=.35,depth=2.6) for i in range(14)],9.96,3,'C18723006 排线焊盘，0.62 mm 间距',lambda r:'"F.Cu" "F.Mask"')
