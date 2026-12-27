"""生成 design/kicad/ 的符号库、封装库和原理图各页。坐标单位 u = 2.54 mm，Y 向下。
用法：python3 sch14.py KiCad官方封装目录 [输出目录]。只建初稿，之后以 KiCad 里的改动为准，不要再覆盖。"""
import csv,re,sys,uuid,shutil
from pathlib import Path
D=Path(__file__).resolve().parent;OUT=Path(sys.argv[2]) if len(sys.argv)>2 else D.parents[1]/'design/kicad';U=2.54;PRJ='JK14';NS=uuid.UUID('6f1d7a10-14d4-4c1e-9b1e-000000000014')
uid=lambda s:str(uuid.uuid5(NS,s));f=lambda v:f'{round(v,4):g}'
BOM={r['ref']:r for r in csv.DictReader(open(D/'bom.csv',encoding='utf-8-sig'))}
FP={'R_0402':'Resistor_SMD/R_0402_1005Metric','R_0805':'Resistor_SMD/R_0805_2012Metric','C_0402':'Capacitor_SMD/C_0402_1005Metric','C_0805':'Capacitor_SMD/C_0805_2012Metric','C_1206':'Capacitor_SMD/C_1206_3216Metric',
 'SOD-123F':'Diode_SMD/D_SOD-123F','SOT23':'Package_TO_SOT_SMD/SOT-23','SOT-23-6 DBV':'Package_TO_SOT_SMD/SOT-23-6','0603':'Fuse/Fuse_0603_1608Metric','LED 0603':'LED_SMD/LED_0603_1608Metric',
 'JST PH 2.0 RA':'Connector_JST/JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal','VQFN-HR12 RUX':'Package_DFN_QFN/Texas_VQFN-HR-12_2x2.5mm_P0.5mm','VQFN16 RGV':'Package_DFN_QFN/Texas_RGV0016A_VQFN-16-1EP_4x4mm_P0.65mm_EP2.1x2.1mm',
 '圆形焊盘':'TestPoint/TestPoint_Pad_D1.0mm','VQFN-HR10 RPW':'Texas_RPW0010A','SOT-23-6 DDC':'Package_TO_SOT_SMD/TSOT-23-6',
 'C_0603':'Capacitor_SMD/C_0603_1608Metric','VSON-HR10 DLA':'Texas_DLA0010A','VSON6 DMQ':'Texas_DMQ0006A','DSBGA6 YZP':'Package_BGA/Texas_DSBGA-6_0.9x1.4mm_Layout2x3_P0.5mm','WSON6 DRV':'Package_SON/WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm',
 '1008':'Inductor_SMD/L_1008_2520Metric','UQFN10 RSW':'TI_RSW0010A','UQFN16 RSV':'TI_RSV0016A','X2QFN12 RWB':'Package_DFN_QFN/Texas_X2QFN-12_1.6x1.6mm_P0.4mm','SOT-5X3 DRL':'Package_TO_SOT_SMD/SOT-553','SOT-9X3 DRT-3':'Package_TO_SOT_SMD/Texas_DRT-3',
 'X1SON2 DPY':'TI_DPY0002A','X2SON4 DQN':'Package_SON/Texas_X2SON-4_1x1mm_P0.65mm','TQFP-100':'Package_QFP/TQFP-100_14x14mm_P0.5mm','caBGA256':'Package_BGA/BGA-256_14.0x14.0mm_Layout16x16_P0.8mm_Ball0.45mm_Pad0.32mm_NSMD','TFBGA54':'Package_BGA/Alliance_TFBGA-54_8x8mm_Layout9x9_P0.8mm','WSON8-EP':'Package_SON/WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm',
 'SOT23-5':'Package_TO_SOT_SMD/SOT-23-5','HCMOS 3225-4':'Crystal/Crystal_SMD_3225-4Pin_3.2x2.5mm','HRO 16P 顶装卧式':'Connector_USB/USB_C_Receptacle_HRO_TYPE-C-31-M-12','Hirose DM3AT 推推式':'Connector_Card/microSD_HC_Hirose_DM3AT-SF-PEJM5','SMD 顶按':'Button_Switch_SMD/SW_SPST_B3U-1000P','1.27 mm × 8':'Button_Switch_SMD/SW_DIP_SPSTx08_Slide_KingTek_DSHP08TS_W7.62mm_P1.27mm',
 'Alps SLLB5 卧式三向':'SLLB510100','LED 0402':'LED_SMD/LED_0402_1005Metric','Probe':'TestPad_D1.3mm','WROOM-1U 64 位含 EP':'ESP32-S31-WROOM-1U','Edge':'JK14_Edge260','14 焊盘 0.35×2.6，间距 0.62':'OLED_FPC14_P0.62','201610':'Inductor_SMD/L_Murata_DFE201610P'}
# ---------- 符号 ----------
LIB={}
def eff(size=1.27,just='',hide=False):return f'(effects (font (size {size} {size})){f" (justify {just})" if just else ""}{" (hide yes)" if hide else ""})'
def sym(name,pins,art,ref='U',names=True,power=False,nums=True):
    """pins: (编号, 名称, x, y, 方向, 长度, 类型)，u 为单位，Y 向下；方向为引脚朝向本体的角度。"""
    LIB[name]={p[0]:(p[2],p[3]) for p in pins}
    s=f'(symbol "{name}" {"(power)" if power else ""} (pin_numbers (hide {"no" if nums else "yes"})) (pin_names (offset 0.762) (hide {"no" if names else "yes"})) (exclude_from_sim no) (in_bom yes) (on_board yes)'
    for k,v in (('Reference',ref),('Value',name),('Footprint',''),('Datasheet',''),('Description','')):s+=f'(property "{k}" "{v}" (at 0 0 0) {eff(hide=k not in ("Reference","Value"))})'
    s+=f'(symbol "{name}_0_1" {art})(symbol "{name}_1_1"'
    for n,t,x,y,a,l,k in pins:s+=f'(pin {k} line (at {f(x*U)} {f(-y*U)} {a}) (length {f(l*U)}) (name "{t}" {eff()}) (number "{n}" {eff(1.0)}))'
    SYMS[name]=s+'))'
SYMS={}
rect=lambda a,b,c,d,fill='background',w=.254:f'(rectangle (start {f(a*U)} {f(-b*U)}) (end {f(c*U)} {f(-d*U)}) (stroke (width {w}) (type default)) (fill (type {fill})))'
line=lambda *p,w=.254,fill='none':'(polyline (pts '+' '.join(f'(xy {f(x*U)} {f(-y*U)})' for x,y in p)+f') (stroke (width {w}) (type default)) (fill (type {fill})))'
circ=lambda x,y,r,fill='none':f'(circle (center {f(x*U)} {f(-y*U)}) (radius {f(r*U)}) (stroke (width .254) (type default)) (fill (type {fill})))'
two=lambda a='1',b='2',l=.5:[(a,'',0,-1.5,270,l,'passive'),(b,'',0,1.5,90,l,'passive')]
sym('R',two(),rect(-.4,-1,.4,1,'none'),'R',False,nums=False)
sym('C',two(l=1.3),line((-.8,-.2),(.8,-.2),w=.4)+line((-.8,.2),(.8,.2),w=.4),'C',False,nums=False)
sym('FUSE',two(),rect(-.4,-1,.4,1,'none')+line((0,-1),(0,1)),'F',False,nums=False)
sym('TVS',[('1','K',0,-1.5,270,1,'passive'),('2','A',0,1.5,90,1,'passive')],line((-.6,.5),(.6,.5),(0,-.5),(-.6,.5),fill='outline')+line((-.6,-.2),(-.6,-.5),(.6,-.5),(.6,-.8)),'D',False)
sym('BAV199A',[('3','K',0,-1.5,270,1,'passive'),('1','A',0,1.5,90,1,'passive'),('2','',-1.5,0,0,1,'passive')],line((-.6,.5),(.6,.5),(0,-.5),(-.6,.5),fill='outline')+line((-.6,-.5),(.6,-.5)),'D',False)
sym('LED',[('2','A',0,-1.5,270,1,'passive'),('1','K',0,1.5,90,1,'passive')],line((-.6,-.5),(.6,-.5),(0,.5),(-.6,-.5),fill='outline')+line((-.6,.5),(.6,.5))+line((.8,-.3),(1.3,.2))+line((.8,.2),(1.3,.7)),'D',False)
sym('NTC',two(),rect(-.4,-1,.4,1,'none')+line((-.8,1),(-.4,1),(.7,-1)),'RT',False,nums=False)
sym('PAD',[('1','',0,1,90,.6,'passive')],circ(0,0,.4),'TP',False,nums=False)
sym('NMOS',[('1','G',-2,0,0,1.1,'input'),('3','D',1,-2,270,1,'passive'),('2','S',1,2,90,1,'passive')],circ(.25,0,1.15)+line((-.9,0),(-.4,0))+line((-.4,-.7),(-.4,.7))+line((-.1,-.8),(-.1,-.4))+line((-.1,-.2),(-.1,.2))+line((-.1,.4),(-.1,.8))+line((-.1,-.6),(1,-.6),(1,-1))+line((-.1,.6),(1,.6),(1,1))+line((-.1,0),(.5,0),(.5,.6))+line((-.05,0),(.25,-.18),(.25,.18),(-.05,0),fill='outline'),'Q',False)
sym('PMOS',[('3','D',-3,0,0,1.6,'passive'),('2','S',3,0,180,1.6,'passive'),('1','G',0,3,90,1.7,'input')],
 line((-1.4,0),(-.7,0),(-.7,.5))+line((1.4,0),(.7,0),(.7,.5))+line((-1,.5),(-.4,.5))+line((-.3,.5),(.3,.5))+line((.4,.5),(1,.5))+line((-1,.9),(1,.9))+line((0,.9),(0,1.3))+line((0,.5),(0,.2),(.7,.2))
 +line((-1.4,0),(-1.4,-.9),(-.4,-.9))+line((1.4,0),(1.4,-.9),(.3,-.9))+line((-.4,-1.3),(-.4,-.5),(.3,-.9),(-.4,-1.3),fill='outline')+line((.3,-1.3),(.3,-.5)),'Q',False)
sym('BAT_CONN',[('1','+',3,0,180,1,'passive'),('2','−',3,2,180,1,'passive'),('MP','MP',3,4,180,1,'passive')],rect(-1.5,-1,2,5),'J')
W=5
def ic(name,L,R,T,B,top,bot,w=W):
    p=[(n,t,-w-2,y,0,2,k) for n,t,y,k in L]+[(n,t,w+2,y,180,2,k) for n,t,y,k in R]+[(n,t,x,top-2,270,2,k) for n,t,x,k in T]+[(n,t,x,bot+2,90,2,k) for n,t,x,k in B]
    sym(name,p,rect(-w,top,w,bot))
P,I,O,OC,PI,PO='passive','input','output','open_collector','power_in','power_out'
ic('TPS259470A',[('5','IN',-3,PI),('1','EN/UVLO',0,I),('2','OVLO',5,I)],[('6','OUT',-3,PO),('4','~{FLT}',2,OC),('3','AUXOFF',4,OC)],[],[('7','DVDT',-4,P),('10','ITIMER',-1,P),('9','ILM',1,P),('8','GND',4,PI)],-5,9)
ic('TPS2121',[('7','IN1',-5,PI),('6','PR1',-3,I),('5','OV1',-1,I),('2','IN2',5,PI),('3','CP2',7,I),('4','OV2',9,I)],[('1','OUT',-5,PO),('8','OUT',-3,P),('9','ST',5,P)],[],[('11','SS',-3,P),('10','ILM',0,P),('12','GND',4,PI)],-7,11)
ic('BQ21040',[('6','VIN',-2,PI),('1','TS',2,I)],[('2','OUT',-2,PO),('3','~{CHG}',4,OC)],[],[('4','ISET',-2,P),('5','GND',3,PI)],-4,8)
ic('INA3221',[('12','IN+1',-6,I),('11','IN−1',-4,I),('15','IN+2',-1,I),('14','IN−2',1,I),('2','IN+3',4,I),('1','IN−3',6,I)],[('4','VS',-6,PI),('16','VPU',-4,P),('5','A0',-2,I),('6','SCL',1,I),('7','SDA',3,'bidirectional'),('8','~{WARN}',5,OC),('9','~{CRIT}',7,OC),('10','PV',9,OC),('13','TC',11,OC)],[],[('3','GND',-1,PI),('17','EP',1,P)],-8,13)
ic('TPS3701',[('3','INA',-3,I),('4','INB',0,I)],[('1','OUTA',-3,OC),('6','OUTB',0,OC)],[('5','VDD',0,PI)],[('2','GND',0,PI)],-5,2,4)
ic('TPS63802',[('10','VIN',-4,PI),('1','EN',1,I),('2','MODE',4,I)],[('6','VOUT',-4,PO),('4','FB',-1,I),('5','PG',4,OC)],[('9','L1',-1.5,P),('7','L2',1.5,P)],[('3','AGND',-1,PI),('8','GND',1,PI)],-6,6)
ic('TPS6282x',[('6','VIN',-4,PI),('1','EN',1,I)],[('5','SW',-4,P),('3','FB',-1,I),('2','PG',4,OC)],[],[('4','GND',0,PI)],-6,6)
ic('TPS2553',[('6','IN',-4,PI),('4','EN',1,I)],[('1','OUT',-4,PO),('3','~{FAULT}',1,OC)],[],[('5','ILIM',-2,P),('2','GND',1,PI),('7','EP',3,P)],-6,5)
ic('TPS22963C',[('A2','VIN',-4,PI),('B2','VIN',-3,P),('C2','ON',1,I)],[('A1','VOUT',-4,PO),('B1','VOUT',-3,P)],[],[('C1','GND',0,PI)],-6,3)
arc=lambda x0,x1:f'(arc (start {f(x0*U)} 0) (mid {f((x0+x1)/2*U)} {f(abs(x1-x0)/2*U)}) (end {f(x1*U)} 0) (stroke (width .254) (type default)) (fill (type none)))'
sym('L',[('1','',-1.5,0,0,.3,'passive'),('2','',1.5,0,180,.3,'passive')],''.join(arc(-1.2+.6*i,-.6+.6*i) for i in range(4)),'L',False,nums=False)
def pwr(name,down=False):
    a=line((0,0),(0,.4))+line((-.7,.4),(.7,.4),w=.3)+line((-.45,.65),(.45,.65),w=.3)+line((-.2,.9),(.2,.9),w=.3) if down else line((0,0),(0,-.6))+line((-.5,-.6),(.5,-.6),w=.4)
    sym(name,[('1',name,0,0,90 if not down else 270,0,PI)],a,'#PWR',False,True,False)
for n in ('5V_BUS','VSYS','AON_3V3','ESP_3V3','FPGA_3V3','FPGA_2V5','FPGA_1V1','V5_BUF','TF_3V3'):pwr(n)
pwr('GND',True);sym('PWR_FLAG',[('1','pwr',0,0,90,0,PO)],line((0,0),(0,-.4),(-.4,-.7),(0,-1),(.4,-.7),(0,-.4)),'#FLG',False,True,False)
# ---------- 图纸 ----------
body=[];wires=[];used=[];cnt={'#PWR':0,'#FLG':0};ROOT=uid('root');SHEET=uid('sheet:power');PAGES=[]
esc=lambda s:s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')
def val(r):
    b=BOM[r];v=b['value']
    if r[0]=='R' and r[1]!='T' and 'Ω' in v and 'm' not in v:
        x=float(v.split()[0]);return f'{x/1e6:g}M' if x>=1e6 else f'{x/1e3:g}k' if x>=1e3 else f'{x:g}Ω'
    if r[0]=='L':return v.replace(' ','')
    if r[0]=='C':v=max((z['value'] for z in BOM.values() if z['mpn']==b['mpn']),key=len)
    if r[0]=='C':return ' '.join(re.sub(r'\s*(µF|nF|pF)',r'\1',v).split()[:2]) if ' ' in v else v
    return '3A' if r=='F1000' else 'PH2.0 2P' if r=='J6' else v if r[0]=='R' and 'mΩ' in v else b['mpn'].split(',')[0].replace('ARPWR','A').replace('RUXR','').replace('DBVR','').replace('AIRGVR','').replace('DDCR','').replace('CYZPR','C').replace('DLAR','').replace('RNMR','').replace('DMQR','').replace('DRVR','')
def put(lib,x,y,ref=None,rot=0,mir=False,tx=None,just='left',dy=(-.45,.45),value=None,unit=1):
    """放一个元件，返回各引脚的绝对坐标（u）。"""
    if ref is None:k='#FLG' if lib=='PWR_FLAG' else '#PWR';cnt[k]+=1;ref=f'{k}{cnt[k]:03d}'
    part=ref in BOM
    pins={}
    for n,(a,b) in LIB[lib if unit==1 else f'{lib}#{unit}'].items():
        if mir:a=-a
        if rot==90:a,b=b,-a
        pins[n]=(round(x+a,3),round(y+b,3))
    s=f'(symbol (lib_id "{PRJ}:{lib}") (at {f((x+2)*U)} {f((y+2)*U)} {rot}) {"(mirror y)" if mir else ""} (unit {unit}) (exclude_from_sim no) (in_bom {"yes" if part else "no"}) (on_board {"no" if part and BOM[ref]["status"]=="外接" else "yes"}) (dnp no) (uuid "{uid("s:"+ref+(f"#{unit}" if unit>1 else ""))}")'
    b=BOM.get(ref);fp=''
    if b:
        q='' if b['status']=='外接' else 'Inductor_SMD/L_0603_1608Metric' if ref=='FB2000' else 'TestPad_D1.3mm' if ref[:2]=='TD' else FP[b['package']];fp=f'{PRJ}:{q.split("/")[-1]}' if q else '';used.append((ref,lib,q))
    ang=90 if rot else 0
    if tx is None:tx=(.75,0)
    j=just if not mir else {'left':'right','right':'left','':''}[just]
    if part:s+=f'(property "Reference" "{ref}" (at {f(((x+tx[0])+2)*U)} {f(((y+tx[1]+dy[0])+2)*U)} {ang}) {eff(just=j)})(property "Value" "{esc(value or val(ref))}" (at {f(((x+tx[0])+2)*U)} {f(((y+tx[1]+dy[1])+2)*U)} {ang}) {eff(just=j)})'
    else:
        h=lib in('GND','PWR_FLAG');s+=f'(property "Reference" "{ref}" (at {f((x+2)*U)} {f((y+2)*U)} 0) {eff(hide=True)})(property "Value" "{lib}" (at {f((x+2)*U)} {f(((y-1.15)+2)*U)} 0) {eff(hide=h)})'
    s+=f'(property "Footprint" "{fp}" (at {f((x+2)*U)} {f((y+2)*U)} 0) {eff(hide=True)})(property "Datasheet" "{esc(b["source"]) if b and b["source"].startswith("http") else ""}" (at {f((x+2)*U)} {f((y+2)*U)} 0) {eff(hide=True)})'
    if b:s+=f'(property "MPN" "{esc(b["mpn"])}" (at {f((x+2)*U)} {f((y+2)*U)} 0) {eff(hide=True)})(property "用途" "{esc(b["role"])}" (at {f((x+2)*U)} {f((y+2)*U)} 0) {eff(hide=True)})'
    s+=''.join(f'(pin "{n}" (uuid "{uid(ref+"."+n)}"))' for n in pins)
    body.append(s+f'(instances (project "{PRJ}" (path "/{ROOT}/{SHEET}" (reference "{ref}") (unit {unit})))))');PINS.extend(pins.values());return pins
PINS=[]
def w(*p):
    for a,b in zip(p,p[1:]):
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        if a!=b:wires.append((a,b))
def lab(t,x,y,side='l',glob=None):
    """side：文字向左 l 或向右 r 延伸。glob 为全局标签形状。"""
    a,j=(180,'right') if side=='l' else (0,'left')
    if glob:body.append(f'(global_label "{t}" (shape {glob}) (at {f((x+2)*U)} {f((y+2)*U)} {a}) (fields_autoplaced yes) {eff(just=j)} (uuid "{uid(f"g:{t}:{x}:{y}")}") (property "Intersheetrefs" "" (at 0 0 0) {eff(hide=True)}))')
    else:body.append(f'(label "{t}" (at {f((x+2)*U)} {f((y+2)*U)} {a}) {eff(just=j+" bottom")} (uuid "{uid(f"l:{t}:{x}:{y}")}"))')
    ENDS.append((x,y))
ENDS=[]
def nc(p):body.append(f'(no_connect (at {f((p[0]+2)*U)} {f((p[1]+2)*U)}) (uuid "{uid(f"nc:{p}")}"))')
def text(t,x,y,size=1.27,bold=False):body.append(f'(text "{esc(t)}" (exclude_from_sim no) (at {f((x+2)*U)} {f((y+2)*U)} 0) (effects (font (size {size} {size}){" (bold yes)" if bold else ""}) (justify left top)) (uuid "{uid("t:"+t+str((x,y)))}"))')
def box(x0,y0,x1,y1,title,note=''):
    body.append(f'(rectangle (start {f((x0+2)*U)} {f((y0+2)*U)}) (end {f((x1+2)*U)} {f((y1+2)*U)}) (stroke (width 0.2) (type dash) (color 110 130 140 1)) (fill (type none)) (uuid "{uid("b:"+title)}"))')
    text(title,x0+.8,y0+.7,2.2,True)
    if note:text(note,x0+.8,y0+2.2,1.4)
def gnd(x,y):put('GND',x,y)
def vert(lib,x,y,ref,g=True,**k):
    """竖放两脚件，上脚在 (x,y)，下脚接地。"""
    p=put(lib,x,y+1.5,ref,**k)
    if g:gnd(x,y+3)
    return p
def div(x,y,hi,lo,tap=None):
    """从 (x,y) 向下的分压，抽头在 y+3。"""
    vert('R',x,y,hi,False);vert('R',x,y+3,lo)
    if tap:w((x,y+3),(x-.5,y+3));lab(tap,x-.5,y+3)
    return (x,y+3)
def efuse(x,y,ic_,rail,out,sense,pre,refs,left,battery=False):
    q=lambda a,b:(round(x+a,3),round(y+b,3))
    put('TPS259470A',x,y,ic_,tx=(-W,-6.1),dy=(-.45,.45))
    en=div(x-11,y-3,refs['en1'],refs['en0']);w(en,q(-7,0))
    if battery:w(q(-7,5),q(-8,5));gnd(x-8,y+5)
    else:div(x-16,y-3,refs['ov1'],refs['ov0'],pre+'_OVLO');lab(pre+'_OVLO',x-7,y+5)
    xs=left(x,y);w((xs,y-3),q(-7,-3))
    vert('C',x-4,y+11,refs['dv'],tx=(-1,0),just='right');nc(q(-1,11));vert('R',x+1,y+11,refs['ilm'],tx=(.75,.6));gnd(x+4,y+11)
    w(q(7,2),q(9,2));lab('PWR_FLT_N',x+9,y+2,'r','output');nc(q(7,4))
    vert('C',x+11,y-3,refs['co'],tx=(1,0))
    if sense:
        w(q(7,-3),q(16.5,-3));put('R',x+18,y-3,sense[0],rot=90,tx=(0,-1.25),just='',dy=(-.45,.45));w(q(19.5,-3),q(26,-3));lab(sense[1],x+12.2,y-3,'r');lab(out,x+20.5,y-3,'r');put('PWR_FLAG',x+26,y-3)
    else:w(q(7,-3),q(15,-3));lab(out,x+15,y-3,'r')
def inlet(net,tvs,cap):
    def go(x,y):
        lab(net,x-32,y-3,'l','input');vert('TVS',x-30.5,y-3,tvs,tx=(1,0));vert('C',x-25.5,y-3,cap,tx=(1,0));put('PWR_FLAG',x-31.5,y-3);return x-32
    return go
# 金手指与调试口
box(4,4,68,34,'1　金手指 5 V 输入','接通 4.19 V，断开 3.80 V，限流 2.5 A，过压 6.02 V 断开')
efuse(41,16,'U1001','EDGE_5V','EDGE_SEL',('R1401','EDGE_LIM'),'EDGE',dict(en1='R1025',en0='R1020',ov1='R1021',ov0='R1022',dv='C1020',ilm='R1023',co='C1023'),inlet('EDGE_5V','D1020','C1022'))
box(4,37,68,67,'2　调试 USB-C 5 V 输入','接通 4.19 V，断开 3.80 V，限流 2.5 A，过压 6.02 V 断开')
efuse(41,49,'U1002','DBG_5V','DBG_SEL',('R1402','DBG_LIM'),'DBG',dict(en1='R1037',en0='R1030',ov1='R1031',ov0='R1032',dv='C1030',ilm='R1033',co='C1033'),inlet('DBG_5V','D1030','C1032'))
def mux(x,y,ic_,n1,n2,pre,r,out,caps):
    q=lambda a,b:(round(x+a,3),round(y+b,3))
    put('TPS2121',x,y,ic_,tx=(-W,-8.1))
    for yy,net,c,a,b in ((-5,n1,r['c1'],('ov1h','ov1l','OV1'),('prh','prl','PR1')),(5,n2,r['c2'],('ov2h','ov2l','OV2'),('cph','cpl','CP2'))):
        if net=='5V_BUS':put('5V_BUS',x-32,y+yy)
        else:lab(net,x-32,y+yy)
        w((x-32,y+yy),q(-7,yy));vert('C',x-30,y+yy,c,tx=(1,0))
        div(x-21,y+yy,r[a[0]],r[a[1]],pre+a[2]);div(x-14,y+yy,r[b[0]],r[b[1]],pre+b[2])
    for t,yy in (('PR1',-3),('OV1',-1),('CP2',7),('OV2',9)):lab(pre+t,x-7,y+yy)
    vert('C',x-3,y+13,r['ss'],tx=(-1,0),just='right');vert('R',x,y+13,r['ilm'],tx=(.75,.6));gnd(x+4,y+13)
    w(q(7,-3),q(8,-3),q(8,-5));w(q(7,5),q(9,5));gnd(x+9,y+5)
    for i,c in enumerate(caps):vert('C',x+12+6*i,y-5,c,tx=(1,0))
    e=x+12+6*len(caps)-2;w(q(7,-5),(e,y-5));put(out,e,y-5)
box(72,4,134,48,'3　外部电源选择　金手指优先于调试口','金手指降到调试口电压的约 80% 时切换。过压 5.64 V 断开')
mux(110,22,'U101','EDGE_SEL','DBG_SEL','M1_',dict(ov1h='R1000',ov1l='R1001',ov2h='R1002',ov2l='R1003',cph='R1004',cpl='R1005',prh='R1006',prl='R1007',ilm='R1008',ss='C1000',c1='C1001',c2='C1002'),'5V_BUS',['C1003','C1004'])
box(138,4,226,48,'4　总电源选择　外部 5 V 优先于电池','外部电压降到电池电压的约 95% 时，5 µs 内切到电池。VSYS 储能 6 颗')
mux(178,22,'U102','5V_BUS','BAT_SEL','M2_',dict(ov1h='R1010',ov1l='R1011',ov2h='R1012',ov2l='R1013',cph='R1014',cpl='R1015',prh='R1016',prl='R1017',ilm='R1018',ss='C1010',c1='C1011',c2='C1012'),'VSYS',['C1013','C1014','C1015','C1016','C1017','C1018'])
# 电池接入
box(4,70,68,98,'5　电池接入　防反接与双向截止','J6 的 1 脚为正。未接电池或接反时，两颗 PMOS 都不导通')
x,y=10,79
p=put('BAT_CONN',x,y,'J6',tx=(-1.5,-1.9));w((x+3,y+2),(x+4,y+2),(x+4,y+4),(x+3,y+4));gnd(x+4,y+4)
w((x+3,y),(x+5.5,y));put('FUSE',x+7,y,'F1000',rot=90,tx=(0,-1.25),just='');w((x+8.5,y),(x+16,y));lab('BAT_F',x+9,y,'r')
put('PMOS',x+19,y,'Q1112',tx=(0,-2.4),just='');w((x+22,y),(x+28,y));put('PMOS',x+31,y,'Q1113',mir=True,tx=(0,-2.4),just='');w((x+34,y),(x+41.5,y));lab('BAT_SNS',x+35,y,'r')
put('R',x+43,y,'R1403',rot=90,tx=(0,-1.25),just='');w((x+44.5,y),(x+47,y));lab('BAT',x+47,y,'r')
c=x+25;vert('R',c,y,'R1119',False);w((x+19,y+3),(x+31,y+3));vert('R',c,y+3,'R1120',False);put('NMOS',c-1,y+8,'Q1111',tx=(2.4,0));gnd(c,y+10)
g=y+8;w((c-3,g),(x+13,g));vert('R',x+18,g,'R1118');vert('BAV199A',x+13,g,'D1111',tx=(1,0));nc((x+11.5,g+1.5));w((x+13,y),(x+13,y+2));vert('R',x+13,y+2,'R1123',False);w((x+13,y+5),(x+13,g))
# 电池放电限流
box(72,51,134,81,'6　电池放电限流','断开 3.13 V，恢复 3.44 V，限流 1.78 A。阻断倒灌')
def batin(x,y):lab('BAT',x-19,y-3);vert('C',x-17,y-3,'C1465',tx=(1,0));return x-19
efuse(105,63,'U1062','BAT','BAT_SEL',None,'BATL',dict(en1='R1413',en0='R1414',dv='C1463',ilm='R1415',co='C1466'),batin,True)
# 充电
box(138,51,226,81,'7　充电　单节锂电池 4.2 V，450 mA','RT1000 贴在电芯上，不在板上，未接时不充电。CHG_STOP 为高时暂停充电，默认充电')
x,y=184,63
put('BQ21040',x,y,'U1061',tx=(-W,-5.1));put('5V_BUS',x-14,y-2);w((x-14,y-2),(x-7,y-2));vert('C',x-12,y-2,'C1461',tx=(1,0))
t=y+5;w((x-7,y+2),(x-8,y+2),(x-8,t),(x-36,t));vert('R',x-12,t,'R1412');put('NMOS',x-20,t+2,'Q1110',tx=(2.4,0));gnd(x-19,t+4)
w((x-22,t+2),(x-26,t+2));vert('R',x-24,t+2,'R1117');lab('CHG_STOP',x-26,t+2,'l','input')
put('PAD',x-36,t-1,'TP1000',tx=(.8,0),value='测温焊盘');vert('NTC',x-36,t,'RT1000',tx=(1.1,0),value='10k');w((x-36,t+3),(x-39,t+3));put('PAD',x-39,t+2,'TP1001',tx=(-.8,0),just='right',value='测温焊盘')
w((x+7,y-2),(x+16,y-2));vert('C',x+11,y-2,'C1462',tx=(1,0));lab('BAT',x+16,y-2,'r')
w((x+7,y+4),(x+28,y+4));lab('CHG_N',x+28,y+4,'r','output');put('LED',x+24,y+2.5,'D4',tx=(1.6,0));vert('R',x+24,y-2,'R4070',False);put('AON_3V3',x+24,y-2)
vert('R',x-2,y+10,'R1411');gnd(x+3,y+10)
# 测量
box(72,84,134,117,'8　三路电压电流测量','I²C 地址 0x41。电池放电为正')
x,y=93,97
put('INA3221',x,y,'U1063',tx=(-W,-9.1))
for t,yy in (('EDGE_LIM',-6),('EDGE_SEL',-4),('DBG_LIM',-1),('DBG_SEL',1),('BAT_SNS',4),('BAT',6)):lab(t,x-7,y+yy)
w((x+7,y-6),(x+27,y-6));w((x+7,y-4),(x+8.5,y-4),(x+8.5,y-6));w((x+7,y-2),(x+8.5,y-2),(x+8.5,y-4));put('ESP_3V3',x+10,y-6);vert('C',x+12,y-6,'C1467',tx=(1,0))
for r,xx,yy in (('R1421',19,1),('R1422',23,3),('R1423',27,5)):vert('R',x+xx,y-6,r,False);w((x+xx,y-3),(x+xx,y+yy))
w((x+7,y+1),(x+30,y+1));w((x+7,y+3),(x+30,y+3));w((x+7,y+5),(x+30,y+5));w((x+7,y+7),(x+8.5,y+7),(x+8.5,y+5))
lab('PWR_SCL',x+30,y+1,'r','input');lab('PWR_SDA',x+30,y+3,'r','bidirectional');lab('PWR_INT',x+30,y+5,'r','output');nc((x+7,y+9));nc((x+7,y+11))
w((x-1,y+15),(x+1,y+15));gnd(x,y+15);w((x-1,y+15),(x,y+15))
# 监测
box(138,84,226,117,'9　电压窗口监测','两个输入升到 4.55 V 起为正常，低于 4.48 V 或高于 5.45 V 为异常。VSYS 相应为 3.00、2.96、5.47 V。输出上拉在 U1030 内部')
def mon(x,y,u,net,glob,rs,cap,out):
    if glob:lab(net,x-11,y-6,'l','input');w((x-11,y-6),(x-10,y-6))
    else:put(net,x-10,y-6)
    vert('R',x-10,y-6,rs[0],False);vert('R',x-10,y-3,rs[1],False);vert('R',x-10,y,rs[2]);w((x-10,y-3),(x-6,y-3));w((x-10,y),(x-6,y))
    put('TPS3701',x,y,u,tx=(-3.9,-6));put('AON_3V3',x,y-7);w((x,y-7),(x+8,y-7));vert('C',x+8,y-7,cap,tx=(1,0));gnd(x,y+4)
    w((x+6,y-3),(x+7,y-3),(x+7,y),(x+6,y));w((x+7,y),(x+8,y));lab(out,x+8,y,'r','output')
mon(156,102,'U1020','EDGE_5V',1,('R1210','R1211','R1212'),'C1210','EDGE_5V_OK')
mon(185,102,'U1021','DBG_5V',1,('R1215','R1216','R1217'),'C1215','DBG_VBUS_OK')
mon(211,102,'U117','VSYS',0,('R1200','R1201','R1202'),'C1200','VSYS_OK')
def page(name,title,size):
    """收起当前页，换下一页。"""
    PAGES.append((name,title,size,SHEET,body[:],wires[:],junctions()))
    for l in (body,wires,PINS,ENDS):l.clear()
def junctions():
    ends=[p for a,b in wires for p in (a,b)]+PINS;J=set()
    for p in set(ends+ENDS):
        n=ends.count(p);thru=sum(1 for a,b in wires if p not in(a,b) and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]))
        if n+2*thru>=3:J.add(p)
    return J
# 说明
box(4,101,68,117,'说明')
text('1. 未标注的电阻为 1%，阻值按手册公差计算，未仿真、未实测。\n2. 五边形标签和电源符号通往其他页。\n3. 旗形标志只供电气规则检查，不是元件。\n4. U1022 监测 OTG 口，放在 USB 页。稳压电源在下一页。',4.8,103.6,1.5)
put('GND',62,112.5);put('PWR_FLAG',62,112.5)
page('power_input','供电与充电','594 356')
# ---------- 第二页：稳压电源 ----------
SHEET=uid('sheet:rails')
def dis(x,y,r,q_,g,net):
    """泄放：从 (x,y) 经电阻和 NMOS 到地。"""
    vert('R',x,y,r,False);put('NMOS',x-1,y+5,q_,tx=(2.4,0));gnd(x,y+7);w((x-3,y+5),(x-6,y+5));vert('R',x-6,y+5,g,tx=(.75,.6));lab(net,x-6,y+5,'l','input')
def boost(x,y,u,ci,l,co,hi,lo,net,en=None,pg=None,d=None,rail=True):
    put('TPS63802',x,y,u,tx=(-W-2,-7),dy=(-.9,0));put('L',x,y-8,l,tx=(0,-1.6),just='')
    put('VSYS',x-17,y-4);w((x-17,y-4),(x-7,y-4));vert('C',x-14,y-4,ci,tx=(1,0));w((x-7,y+4),(x-8,y+4));gnd(x-8,y+4)
    if en:lab(en[0],x-16,y+1,'l','input');w((x-16,y+1),(x-7,y+1));vert('R',x-10.5,y+1,en[1],tx=(-.75,0),just='right')
    else:w((x-7,y+1),(x-8.5,y+1),(x-8.5,y-4))
    w((x-1,y+8),(x+1,y+8));gnd(x,y+8)
    div(x+11,y-4,hi,lo);w((x+7,y-1),(x+11,y-1));vert('C',x+16,y-4,co,tx=(1,0))
    e=x+31 if d else x+21;w((x+7,y-4),(e,y-4));put(net,x+22 if d else e,y-4)
    if pg:w((x+7,y+4),(x+8,y+4));lab(pg,x+8,y+4,'r','output')
    else:nc((x+7,y+4))
    if d:dis(e,y-4,*d)
box(4,4,72,30,'1　常供 3.3 V','VSYS 有电即开。供 U1030、信号开关、电压监测和指示灯')
boost(26,18,'U1000','C1160','L1004','C1162','R1160','R1161','AON_3V3')
box(4,33,72,59,'2　S31 3.3 V','RUN_EN 为高时开，按住 PWR 键时关并放电')
boost(26,47,'U112','C1150','L1003','C1152','R1150','R1151','ESP_3V3',('RUN_EN','R1153'),'PG_ESP',('R1154','Q1150','R1155','DIS_ESP'))
box(4,62,72,88,'3　FPGA 3.3 V','U1030 按顺序开关，关断时放电')
boost(26,76,'U111','C1140','L1002','C1142','R1140','R1141','FPGA_3V3',('EN_F3V3','R1143'),'PG_3V3',('R1144','Q1140','R1145','DIS_F3V3'))
def buck(x,y,u,ci,l,co,hi,lo,ff,net,en,rp):
    put('TPS6282x',x,y,u,tx=(-W,-7.1),dy=(-.9,0));put('VSYS',x-17,y-4);w((x-17,y-4),(x-7,y-4));vert('C',x-14,y-4,ci,tx=(1,0))
    lab(en,x-16,y+1,'l','input');w((x-16,y+1),(x-7,y+1));gnd(x,y+8)
    if rp:vert('R',x-10.5,y+1,rp,tx=(-.75,0),just='right')
    w((x+7,y-4),(x+8.5,y-4));put('L',x+10,y-4,l,tx=(0,-1.6),just='');w((x+11.5,y-4),(x+33,y-4));div(x+14,y-4,hi,lo);w((x+7,y-1),(x+19,y-1));vert('C',x+19,y-4,ff,False,tx=(1,0));vert('C',x+25,y-4,co,tx=(1,0))
    put(net,x+31,y-4);put('PWR_FLAG',x+33,y-4);w((x+7,y+4),(x+8,y+4));lab('PG_CORE',x+8,y+4,'r','output')
box(76,4,146,30,'4　FPGA 内核 1.1 V','在 FPGA 3.3 V 之后开，之前关。关断时芯片自行放电。R1173 与 U114 共用')
buck(98,18,'U113','C1170','L1005','C1172','R1170','R1171','C1173','FPGA_1V1','EN_CORE','R1173')
box(76,33,146,59,'5　FPGA 辅助 2.5 V','与 1.1 V 同时开关，两路正常信号并成 PG_CORE')
buck(98,47,'U114','C1180','L1006','C1182','R1180','R1181','C1183','FPGA_2V5','EN_CORE',None)
box(76,62,146,91,'6　5 V 外设','输出 5.03 V。S31 拉低 V5_REQ 时关，默认开。供 OTG 主机输出和屏幕驱动电源')
x,y=108,76
put('TPS63802',x,y,'U109',tx=(-W-2,-7),dy=(-.9,0));put('L',x,y-8,'L1001',tx=(0,-1.6),just='')
put('VSYS',x-27,y-4);w((x-27,y-4),(x-7,y-4));vert('C',x-24,y-4,'C1130',tx=(1,0));vert('C',x-18.5,y-4,'C1131',tx=(1,0))
lab('V5_REQ',x-15,y+1,'l','input');w((x-15,y+1),(x-7,y+1));put('ESP_3V3',x-11.5,y-2);vert('R',x-11.5,y-2,'R1133',False);w((x-7,y+4),(x-8,y+4));gnd(x-8,y+4)
w((x-1,y+8),(x+1,y+8));gnd(x,y+8);div(x+11,y-4,'R1130','R1131');w((x+7,y-1),(x+11,y-1));w((x+7,y+4),(x+8,y+4));lab('V5_PG',x+8,y+4,'r','output')
for i,c_ in enumerate(('C1132','C1133','C1134')):vert('C',x+16+5.5*i,y-4,c_,tx=(1,0))
w((x+7,y-4),(x+33,y-4));put('V5_BUF',x+33,y-4)
box(150,4,226,30,'7　OTG 主机输出限流','限流典型 591 mA，承诺持续 500 mA。只在独立模式由 U1030 开启')
x,y=172,18
put('TPS2553',x,y,'U108',tx=(-W,-7.1),dy=(-.9,0));put('V5_BUF',x-17,y-4);w((x-17,y-4),(x-7,y-4));vert('C',x-14,y-4,'C1103',tx=(1,0))
lab('HOST_EN',x-16,y+1,'l','input');w((x-16,y+1),(x-7,y+1));vert('R',x-10.5,y+1,'R1273',tx=(-.75,0),just='right')
vert('R',x-2,y+7,'R1103',tx=(-.75,0),just='right');w((x+1,y+7),(x+3,y+7));gnd(x+2,y+7);w((x+7,y+1),(x+8,y+1));lab('HOST_FLT_N',x+8,y+1,'r','output')
for i,c_ in enumerate(('C1105','C1106','C1107','C1108')):vert('C',x+12+6*i,y-4,c_,tx=(1,0))
w((x+7,y-4),(x+36,y-4));lab('HOST_5V',x+36,y-4,'r')
def switch(x,y,u,ci,vin,en,co):
    put('TPS22963C',x,y,u,tx=(-W,-7.1),dy=(-.9,0))
    if vin=='HOST_5V':lab(vin,x-20,y-4)
    else:put(vin,x-20,y-4)
    w((x-20,y-4),(x-7,y-4));w((x-7,y-3),(x-8,y-3),(x-8,y-4));vert('C',x-17,y-4,ci,tx=(1,0))
    lab(en,x-16,y+1,'l','input');w((x-16,y+1),(x-7,y+1));gnd(x,y+5)
    w((x+7,y-3),(x+8,y-3),(x+8,y-4))
    if co:vert('C',x+17,y-4,co,tx=(1,0))
    return x+7
box(150,33,226,60,'8　OTG 口开关　断电时阻断倒灌','开启约 0.9 ms 缓升。C1105～C1108 只放在这个开关之前。关闭主机输出后，J2_VBUS 经 R1107 放电')
x,y=176,46
a=switch(x,y,'U107','C1067','HOST_5V','HOST_EN','C1068')
w((a,y-4),(x+43,y-4));lab('J2_VBUS',x+43,y-4,'r','output');dis(x+38,y-4,'R1107','Q1100','R1106','J2_DIS')
box(150,63,226,90,'9　TF 卡电源','S31 拉低 V5_REQ 时与 5 V 外设一起关。开启约 0.9 ms 缓升')
x,y=176,76
a=switch(x,y,'U121','C1079','ESP_3V3','V5_REQ',None)
w((a,y-4),(x+21,y-4));put('TF_3V3',x+21,y-4)
page('power_rails','稳压电源','594 292')
exec(open(D/'sch14b.py').read())
# ---------- 写文件 ----------
def sheet(uid_,paper,title,items,lib=''):return f'(kicad_sch (version 20231120) (generator "sch14") (uuid "{uid_}") (paper {paper}) (title_block (title "{title}") (date "2026-12-25") (rev "14") (company "JK-FPGA-DDR4") (comment 1 "初稿，未布线，禁止投板")) (lib_symbols {lib}) {items}'
def main(src):
    OUT.mkdir(parents=True,exist_ok=True);pre=OUT/'JK14.pretty';pre.mkdir(exist_ok=True)
    lib=lambda q:'\n'.join(s.replace(f'(symbol "{n}" ',f'(symbol "{q}{n}" ',1) for n,s in SYMS.items())
    (OUT/'JK14.kicad_sym').write_text(f'(kicad_symbol_lib (version 20231120) (generator "sch14")\n{lib("")}\n)\n')
    for _,_,q in used:
        if '/' in q:a,b=q.split('/');shutil.copy(Path(src)/f'{a}.pretty'/f'{b}.kicad_mod',pre)
    pad=lambda n,x,y,a,b:f'(pad "{n}" smd roundrect (at {x} {y}) (size {a} {b}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio {f(min(.25,.05/min(a,b)))}))'
    def mod(name,W_,H_,cw,ch,pads,d):
        r=lambda x,y,l,t:f'(fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width {t}) (type solid)) (fill no) (layer "{l}"))'
        (pre/f'{name}.kicad_mod').write_text(f'(footprint "{name}" (version 20240108) (generator "sch14") (layer "F.Cu") (descr "{d}") (attr smd) (fp_text reference "REF**" (at 0 {-ch-.8}) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12)))) (fp_text value "{name}" (at 0 {ch+.8}) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12)))) {r(W_/2,H_/2,"F.Fab",.1)} {r(cw,ch,"F.CrtYd",.05)} (fp_circle (center {-cw-.2} {pads[0][2]}) (end {-cw-.1} {pads[0][2]}) (stroke (width .1) (type solid)) (fill solid) (layer "F.SilkS")) '+' '.join(pad(*p) for p in pads)+')\n')
    L=[]
    for n,sx,yy in (('1',-1,-.7),('2',-1,-.225),('3',-1,.225),('4',-1,.7),('7',1,.7),('8',1,.225),('9',1,-.225),('10',1,-.7)):
        L.append((n,.9*sx,yy,.6,.3 if abs(yy)==.7 else .25))
        if abs(yy)==.7:L.append((n,.725*sx,.875 if yy>0 else -.875,.25,.65))
    mod('Texas_RPW0010A',2,2,1.45,1.45,L+[('5',-.25,0,.3,2.4),('6',.25,0,.3,2.4)],'TI RPW0010A，tps25947.pdf 第 73 页')
    mod('Texas_DLA0010A',2,3,1.45,1.75,[(str(i+1),-.9,-1+.5*i,.6,.25) for i in range(5)]+[(str(10-i),.55 if i==2 else .75,-1+.5*i,1.3 if i==2 else .9,.25) for i in range(5)],'TI DLA0010A，tps63802.pdf 第 36 页')
    mod('Texas_DMQ0006A',1.5,1.5,1.25,1,[(str(i+1),-.65,-.5+.5*i,.6,.25) for i in range(3)]+[(str(6-i),.45,-.5+.5*i,1,.2) for i in range(3)],'TI DMQ0006A，tps62826.pdf 第 33 页')
    # 拨轮：原点为转轴，拨盘朝 -Y（板外），端子 1 左、C 公共、T 按下、2 右；用于待画的按键页
    k='(layers "F.Cu" "F.Paste" "F.Mask")'
    (pre/'SLLB510100.kicad_mod').write_text('(footprint "SLLB510100" (version 20240108) (generator "sch14") (layer "F.Cu") (descr "Alps SLLB510100，原厂焊盘图") (attr smd) (fp_text reference "REF**" (at 0 3.4) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12)))) (fp_text value "SLLB510100" (at 0 4.6) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12)))) (fp_line (start -4.75 1.2) (end 4.75 1.2) (stroke (width .1) (type solid)) (layer "F.Fab")) (fp_arc (start -6.6 0) (mid 0 -6.6) (end 6.6 0) (stroke (width .1) (type solid)) (layer "F.Fab")) (fp_rect (start -6.9 -7.9) (end 6.9 1.85) (stroke (width .05) (type solid)) (fill no) (layer "F.CrtYd")) '
     +' '.join(f'(pad "{n}" smd rect (at {x} .95) (size 1 1.3) {k})' for n,x in (('1',-3),('C',-1),('T',1),('2',3)))+' '+' '.join(f'(pad "MP" smd rect (at {s*4.675} -.5) (size .85 3) {k}) (pad "MP" smd rect (at {s*3.748} -3.041 {s*45}) (size .8 1.4) {k}) (pad "" np_thru_hole circle (at {s*1.9} -1) (size 1.1 1.1) (drill 1.1) (layers "*.Cu" "*.Mask"))' for s in (-1,1))+')\n')
    pads2(mod,pre)
    a='';glob=globals_()
    for n,(name,title,size,sid,bd,wr,J) in enumerate(PAGES):
        bd=[b if isinstance(b,str) else label_(b,glob) for b in bd];it='\n'.join(bd)+'\n'+'\n'.join(f'(wire (pts (xy {f((a_[0]+2)*U)} {f((a_[1]+2)*U)}) (xy {f((b[0]+2)*U)} {f((b[1]+2)*U)})) (stroke (width 0) (type default)) (uuid "{uid(f"w:{name}{a_}{b}{i}")}"))' for i,(a_,b) in enumerate(wr))+'\n'+'\n'.join(f'(junction (at {f((p[0]+2)*U)} {f((p[1]+2)*U)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"j:{name}{p}")}"))' for p in sorted(J))
        (OUT/f'{name}.kicad_sch').write_text(sheet(uid('file:'+name),f'"User" {size}',title,it,lib(PRJ+':'))+')\n')
        x0=50.8+101.6*(n%2);y0=55.88+38.1*(n//2)
        a+=f'(sheet (at {x0} {y0}) (size 76.2 25.4) (stroke (width 0.2) (type solid)) (fill (color 0 0 0 0)) (uuid "{sid}") (property "Sheetname" "{title}" (at {x0} {y0-1} 0) {eff(2,"left bottom")}) (property "Sheetfile" "{name}.kicad_sch" (at {x0} {y0+26.2} 0) {eff(1.27,"left top")}) (instances (project "{PRJ}" (path "/{ROOT}" (page "{n+2}")))))'
    t='(text "JK-FPGA-DDR4 第 14 版原理图，共 '+str(len(PAGES))+' 页。" (exclude_from_sim no) (at 50.8 38.1 0) '+eff(2.5,'left')+f' (uuid "{uid("root:t")}"))'
    (OUT/'JK14.kicad_sch').write_text(sheet(ROOT,'"A4"','JK-FPGA-DDR4 第 14 版',a+t)+f'(sheet_instances (path "/" (page "1"))))\n')
    (OUT/'JK14.kicad_pro').write_text('{"meta":{"filename":"JK14.kicad_pro","version":3},"sheets":[]}\n')
    (OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "JK14")(type "KiCad")(uri "${KIPRJMOD}/JK14.kicad_sym")(options "")(descr "第 14 版符号")))\n')
    (OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "JK14")(type "KiCad")(uri "${KIPRJMOD}/JK14.pretty")(options "")(descr "第 14 版封装")))\n')
    print('元件',len({u[0] for u in used}),'页',[(p[1],len(p[5])) for p in PAGES])
if __name__=='__main__':main(sys.argv[1])
