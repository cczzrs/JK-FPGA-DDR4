"""第 14 版几何基准。正面左下角为原点，X 向右、Y 向上，单位 mm。"""
from pathlib import Path
import csv,math,re,sys,collections,subprocess,json,itertools
D=Path(__file__).resolve().parent;ROOT=D.parents[1]
B=ROOT/'build'/'14';B.mkdir(parents=True,exist_ok=True)
S8=D.parent/'08-audit'
def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def refs(rows):return {r['ref']:r for r in rows}
old=refs(read(D.parent/'04-layout/placement.csv'));lands=read(D.parent/'04-layout/lands.csv')
bom=refs(read(D/'bom.csv'));lib=refs(read(D/'footprints.csv'))
for k,r in bom.items():
    if r['status']=='铜面' and k!='J7':lib[k]=dict(w=r['width_mm'],h=r['depth_mm'],pw=r['width_mm'],ph=r['depth_mm'],z=0,kind='铜面',pattern='Probe',source='08',note='')
W,H=69.6,45.
def num(k):
    m=re.search('[0-9]+',k);return int(m[0]) if m else -1
def shape(k,a):
    u=lib[k];w,h,p,q=map(float,(u['w'],u['h'],u['pw'],u['ph']))
    if (abs(a)%180==90)^(k=='SW1'):w,h,p,q=h,w,q,p
    if k in ('J1','J2'):p,q=9.64,7.93
    if k=='J3':p,q=14.65,16.65
    return w,h,p,q
BASEOFF={'J1':(0,-.29,180),'J2':(0,-.29,180),'J3':(0,-.25,0),'J6':(.60,0,-90)}
def offset(k,a=None):
    if k not in BASEOFF:return 0,0
    x,y,b=BASEOFF[k];t=math.radians((b if a is None else a)-b);return round(x*math.cos(t)-y*math.sin(t),5),round(x*math.sin(t)+y*math.cos(t),5)
def box(k,x,y,a):
    w,h,p,q=shape(k,a);dx,dy=offset(k,a);return (x+dx-p/2,y+dy-q/2,p,q)
XY={(r['ref'],r['pin']):(float(r['x_mm']),float(r['y_mm'])) for r in lands if r['pin']}
BASE={'U149':'U130'}
# U1030 TQFP-100：1 脚在左上，逆时针编号，脚距 0.5 mm；引脚表取自 Lattice 官方 MachXO2-1200 Pinout
CP=json.load(open(D/'cpld/balls.json'))
for _i in range(100):
    _t=6-.5*(_i%25);XY['U1030',str(_i+1)]=((-7.6625,_t),(-_t,-7.6625),(7.6625,-_t),(_t,7.6625))[_i//25]
# U1 caBGA-256：16×16，球距 0.8 mm；引脚表 u1.csv 取自 Lattice 官方 LFE5U-25F Pinout，信号按 PIO 名沿用旧封装
U1CSV=D/'u1.csv';BG={r['bg381']:r['ball'] for r in read(U1CSV) if r['bg381']}
for _k in [k for k in XY if k[0]=='U1']:del XY[_k]
for _r in read(U1CSV):XY['U1',_r['ball']]=((int(_r['ball'][1:])-8.5)*.8,(7.5-'ABCDEFGHJKLMNPRT'.index(_r['ball'][0]))*.8)
old['U1']=dict(cx=0,cy=0,kicad_angle_deg=0,side='F')
old['U1030']=dict(cx=0,cy=0,kicad_angle_deg=0,side='F')
def pad(pos,k,p):
    """焊盘在正面坐标系中的投影。"""
    b=BASE.get(k,k);x,y=XY[b,str(p)]
    if k=='J7':return x,y
    s,u,v,a=pos[k];r=old[b];x-=float(r['cx']);y-=float(r['cy']);t=float(r['kicad_angle_deg'])
    if r['side']!=s:x=-x;t=-t
    t=math.radians(a-t);return u+math.cos(t)*x-math.sin(t)*y,v+math.sin(t)*x+math.cos(t)*y
fixed={};obst=[]
def put(s,k,x,y,a=0):
    assert k in lib and k not in fixed,k;fixed[k]=(s,x,y,a)
# 屏幕排线焊盘：14 个，间距 0.62 mm，正面看 1 脚在左
for _i in range(14):XY['JF',str(_i+1)]=(-4.03+.62*_i,0)
old['JF']=dict(cx=0,cy=0,kicad_angle_deg=0,side='F')
MID=34.80   # 板子中轴线：两个 USB-C、8 颗白灯、拨码和 FPGA 都以此居中
J1X,J2X,SWX,BTN=MID-6.45,MID+6.45,16.30,40.20
LEFT,RIGHT=SWX,54.65   # 拨轮、屏幕座与 U1030 共用 LEFT；三灯、三键、测试焊盘与 S31 共用 RIGHT
put('F','U1',MID,16.2,-90);put('F','U2',RIGHT,18.5);put('F','U1030',LEFT,16.2);put('B','J3',55.25,36.415)
put('F','J6',4.4,40.70,180);put('F','SW5',SWX,42.0)   # 转轴 Y=39.0，按钮头伸出板边 1.6 mm
put('F','J1',J1X,41.325,180);put('F','J2',J2X,41.325,180)
put('F','JF',LEFT,33.6);put('F','SW1',MID,28.6,90)
for k,x in (('SW8',RIGHT-4.1),('SW6',RIGHT),('SW7',RIGHT+4.1)):put('F',k,x,BTN,-90)
for i in range(8):put('F',f'D{10+i}',MID-5.6+1.6*i,34.75,90)
for i in range(3):put('F',f'D{4+i}',RIGHT-4.1+4.1*i,43.7)
# 测试焊盘三行八列，按功能分组：电源 | FPGA 配置、S31 串口 | U1030 烧录、模拟输入
PADROWS=([f'TD{i}' for i in range(1,9)],['TD9','TD10','TD11','TD12',None,'TD13','TD14','TD15'],['TD16','TD17','TD18','TD19','TD20',None,'TP1','TP2'])
SILK=dict(zip([f'TD{i}' for i in range(1,21)]+['TP1','TP2'],'VSYS 5V AON S31 F3V3 2V5 1V1 GND PROG INIT DONE GND TX RX GND TCK TMS TDI TDO GND AIN0 AIN1'.split()))
for j,row in enumerate(PADROWS):
    for i,k in enumerate(row):
        if k:put('F',k,RIGHT-7.7+2.2*i,35.5-2.4*j)
def rect(s,x,y,w,h,k):obst.append((s,x,y,w,h,k))
for s in 'FB':
    for x in (0,65.6):rect(s,x,7.5,4,23,'latch')
for x in (-1.9,1.9):rect('B',SWX+x-.75,39.25,1.5,1.5,'SW5 rear')   # 两个 ø1.1 定位孔
for r in lands:
    k=r['ref']
    if k in ('J1','J2') and r['drill']:
        x=float(r['x_mm'])+fixed[k][1]-float(old[k]['cx']);y=float(r['y_mm']);w,h=float(r['width']),float(r['depth'])
        rect('B',x-w/2-.2,y-h/2-.2,w+.4,h+.4,k+' plated/locating')
rect('B',47.43,27.345,15.7,17.7,'J3 courtyard')
for u in (J1X,J2X):rect('F',u-5.32,36.3,10.64,9.2,'USB courtyard')
rect('F',MID-6.12,28.6-4.6,12.24,9.2,'DIP courtyard');rect('F',-.2,35.6,9.2,9.4,'BAT courtyard')
rect('F',LEFT-4.5,25.7,9,6.6,'FPC');rect('F',MID-6.3,33.75,12.6,2.0,'white strip');rect('F',RIGHT-5.6,42.5,11.2,2.0,'legends')
for x in (RIGHT-4.1,RIGHT,RIGHT+4.1):rect('F',x-1.65,BTN-2.4,3.3,4.8,'button access')
# 屏幕折返覆盖区只放 0.60 mm 以下的元件；背面右下角为模拟区，不放数字芯片。
LOW=(LEFT-4.98,27.2,9.96,8.85);QUIET=(59.0,7.6,6.4,4.4);ANT=(64.9,22,4.4,9)
def core():
    from ortools.graph.python import linear_sum_assignment
    slots=[(fixed['U1'][1]+1.83*(i-1.5),fixed['U1'][2]+.93*(j-2.5)) for j in range(6) for i in range(4)]
    a=linear_sum_assignment.SimpleLinearSumAssignment()
    for i in range(21):
        x,y=pad(fixed,'U1',bom[f'C{2000+i}']['role'].split()[0][3:])
        for j,(u,v) in enumerate(slots):a.add_arc_with_cost(i,j,round(1000*((x-u)**2+(y-v)**2)))
    for i in range(21,len(slots)):
        for j in range(len(slots)):a.add_arc_with_cost(i,j,0)
    assert a.solve()==a.OPTIMAL
    for i in range(21):put('B',f'C{2000+i}',*slots[a.right_mate(i)])
def core():   # U1 下 21 颗电容，焊盘对准过孔位；其余背面件避开过孔区
    J=json.load(open(D/'u1caps.json'))['caps']
    for k,(x,y,a,d) in J.items():
        put('B',k,x,y,ANG[a,d])
    rect('B',MID-5.2,11.0,10.4,10.4,'U1 vias')
ANG={(0,1):180,(0,-1):0,(1,1):270,(1,-1):90};core()

