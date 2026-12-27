"""独立核对：只读输出文件，不调用求解器。任何一项不符即报错。"""
import csv,math,itertools,collections
from pathlib import Path
D=Path(__file__).resolve().parent
rd=lambda p:list(csv.DictReader(open(D/p,encoding='utf-8-sig')))
P={r['ref']:r for r in rd('placement.csv')};bom={r['ref']:r for r in rd('bom.csv')}
b=lambda k:tuple(float(P[k][t]) for t in ('x_min','y_min','x_max','y_max'))
gap=lambda a,c:math.hypot(max(0,a[0]-c[2],c[0]-a[2]),max(0,a[1]-c[3],c[1]-a[3]))
cut=lambda a,c:min(a[2],c[2])-max(a[0],c[0])>1e-6 and min(a[3],c[3])-max(a[1],c[1])>1e-6
assert set(P)==set(bom)-{'J7','ANT3000','RT1000','DS1'};print('元件齐全',len(P))
fixedset={'J1','J2','J3','J6','SW1','SW5','SW6','SW7','SW8','U1','U2','JF'}|{f'D{i}' for i in range(4,18)}|{f'R{i}' for i in range(3020,3026)}|{f'TP{i}' for i in range(1,3)};near={}
for s in 'FB':
    g=[(gap(b(a),b(c)),a,c) for a,c in itertools.combinations([k for k in P if P[k]['side']==s],2)];near[s]=min(g);print('正面' if s=='F' else '背面',sum(P[k]['side']==s and P[k]['kind']!='铜面' for k in P),'件，最小间距 %.3f'%near[s][0],near[s][1:],'，小于 0.30 的',len([1 for x,a,c in g if x<.2999]),'处，不含接口',[(round(x,3),a,c) for x,a,c in g if x<.2999][:8])
    assert not [1 for x,a,c in g if x<.2999 and not {a,c}&fixedset]
out=[k for k in P if b(k)[0]<.29 or b(k)[1]<7.59 or b(k)[2]>69.31 or b(k)[3]>44.71];print('距板边不足 0.30 mm',out);assert set(out)<={'SW5','J1','J2','U2','J3'}
for x in ((0,7.5,4,30.5),(65.6,7.5,69.6,30.5)):assert not [k for k in P if cut(b(k),x)]
assert not [k for k in P if P[k]['side']=='B' and float(P[k]['z'] or 0)>2];print('卡扣区无元件，背面高度 ≤ 2 mm')
_x,_y=float(P['JF']['cx']),float(P['JF']['cy']);G=_x-4.98,_y-7.9,_x+4.98,_y+2.45;under=[k for k in P if P[k]['side']=='F' and k!='JF' and cut(b(k),G)];print('屏幕下方',len(under),'件，最高',max([float(P[k]['z'] or 0) for k in under],default=0),'mm')
print('天线馈线区高件',[k for k in P if P[k]['side']=='F' and k!='U2' and cut(b(k),(65.2,22,69.6,31)) and float(P[k]['z'] or 0)>.6])
d2=float(P['J2']['cx'])-float(P['J1']['cx']);assert d2>=12.85;print('USB 中心距',round(float(P['J2']['cx'])-float(P['J1']['cx']),2),'mm，参考 ≥ 12.85')
land=rd('../04-layout/lands.csv');o={r['ref']:float(r['cx']) for r in rd('../04-layout/placement.csv') if r['ref'] in ('J1','J2')}
for r in land:
    if r['ref'] in o and r['drill']:
        x=float(r['x_mm'])-o[r['ref']]+float(P[r['ref']]['cx']);y=float(r['y_mm']);w,h=float(r['width'])/2+.12,float(r['depth'])/2+.12
        hit=[k for k in P if P[k]['side']=='B' and cut(b(k),(x-w,y-h,x+w,y+h))];assert not hit,(r['ref'],hit)
sx=float(P['SW5']['cx'])
for t in (-1.9,1.9):assert not [k for k in P if P[k]['side']=='B' and cut(b(k),(sx+t-.75,39.25,sx+t+.75,40.75))]
print('USB 壳脚、拨轮定位孔背面无元件')
s=rd('s31-pins.csv');sig=[r['信号'] for r in s];used=[r for r in s if r['类别']!='绑带保护'];sp=[r for r in used if r['信号']=='备用'];assert len(used)==51 and len({r['信号'] for r in used})==51 and len(sp)==1;used=[r for r in used if r not in sp]
at={r['信号']:int(r['gpio']) for r in used}
assert all(42<=at[k]<=49 for k in ('AIN0','AIN1','FPGA_REQ','HOST_REQ','V5_REQ','CLK_STOP','CHG_STOP'));assert at['PWR_INT']<=5 and at['EXT5V_WAKE']<=5 and (at['PWR_SCL'],at['PWR_SDA'])==(6,7)
assert [at[k] for k in ('TF_D0','TF_D1','TF_D2','TF_D3','TF_CLK','TF_CMD')]==list(range(20,26));o54=[k for k,v in at.items() if v==54][0];assert o54 in ('LED3','LED4','ESP_JTAG_TCK','ESP_JTAG_TMS','ESP_JTAG_TDI')
print('S31 用 50 脚无重复，备用 GPIO',[r['gpio'] for r in sp],'，GPIO54 =',o54)
e=rd('edge.csv');c=collections.Counter(r['group'] for r in e);assert len(e)==260 and [r['signal'] for r in e if r['pin']=='116']==['CORE_OK'];print('触点 260，地',sum(r['signal']=='GND' for r in e))
u=rd('u1030-pins.csv');import json;cp=json.load(open(D/'cpld/balls.json'));assert len(u)==59==len({r['焊球'] for r in u})==len({r['信号'] for r in u}) and all(r['焊球'] in cp and cp[r['焊球']][1] not in ('TDI','TDO','TCK','TMS','JTAGENB','PROGRAMN','INITN','DONE','SN') for r in u);b={r['信号']:r['焊球'] for r in u};assert (b['cfg_scl'],b['cfg_sda'])==('86','85')
v=open(D/'cpld/top.v').read();import re;pt=set(re.findall(r'[a-z0-9_]+',v.split(');')[0]));assert {re.sub(r'\[.*','',r['信号']) for r in u}<=pt;print('U1030 59 个信号无重复，未占用烧录脚，与逻辑端口一致')
back=[k for k in P if P[k]['side']=='F' and k[0] in 'RCQLF' ];assert P['U1030']['side']=='F';print('正面阻容、三极管、电感：',back);c=lambda *a:sum(float(P[k]['cx']) for k in a)/len(a);ax=[c('J1','J2'),c(*[f'D{i}' for i in range(10,18)]),c('SW1'),c('U1')];assert all(abs(v-34.8)<.01 for v in ax);print('USB、白灯、拨码、FPGA 中心 X',[round(v,2) for v in ax]);X=lambda k:float(P[k]['cx']);assert abs(X('SW5')-X('JF'))<.01 and abs(X('U1030')-X('JF'))<.01 and all(abs(v-X('U2'))<.01 for v in (X('D5'),X('SW6'),c('D4','D5','D6'),c('SW6','SW7','SW8'),c('TD1','TD8')));print('SW5、OLED、U1030 中心 X',X('SW5'),X('JF'),X('U1030'),'；三灯、三键、焊盘、S31 中心 X',X('D5'),X('SW6'),round(c('TD1','TD8'),2),X('U2'));print('正面芯片',[k for k in P if k[0]=='U' and P[k]['side']=='F'])
f=rd('fpga-new-pins.csv');u1={r['ball']:r for r in rd('u1.csv')};n=[r['FPGA球'] for r in f];assert len(set(n))==11 and all(u1[b]['role'] in ('ADC','RESERVE','HMI') for b in n)
j={r['pin']:r for r in e};pad={r['gpio']:r['模组焊盘'] for r in s};led={30:'U1030.'+b_ for b_ in [b['led1']]}|{32:'U1030.'+b['led2'],42:'U2.'+pad[str(at['LED3'])],44:'U2.'+pad[str(at['LED4'])]}
fp={r['信号']:r['FPGA球'] for r in f};led|={p:'U1.'+fp[k] for p,k in ((46,'LED5'),(58,'LED6'),(60,'LED7'),(62,'LED8'))}
assert all(j[str(p)]['endpoint']==v for p,v in led.items());assert sum(r['signal']=='NC' for r in e)==6;print('灯触点与灯脚一致，FPGA 新引脚 11 个无冲突，空触点 6 个\n全部通过')
