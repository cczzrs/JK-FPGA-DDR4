"""可布性检查，只读。输入 build/14/s4.json，先在项目根目录用 KiCad 自带 python3 运行 route14dump.py 得到，直线距离，不等于实际走线。
用法：python3 -B route14.py"""
import json,math,collections,itertools
from pathlib import Path
R=Path(__file__).resolve().parents[2];F=json.load(open(R/'build/14/u1try/m3.json'))
N=collections.defaultdict(list)
for k,f in F.items():
    for p in f['pads']:
        if p['net'] and not p['net'].startswith('unconnected'):N[p['net']].append((p['x'],p['y'],k,p['n'],f['side']))
d=lambda a,b:math.hypot(a[0]-b[0],a[1]-b[1])
def mst(P):
    P=list(P);T=[P.pop(0)];E=[]
    while P:
        a,b=min(((a,b) for a in T for b in P),key=lambda t:d(*t));E.append((a,b));T.append(b);P.remove(b)
    return E
PWR={'GND','FPGA_3V3','AON_3V3','ESP_3V3','VSYS','FPGA_1V1','EDGE_5V','J2_VBUS','DBG_5V','V5_BUF','TF_3V3','5V_BUS','FPGA_2V5'}
def grp(n):
    s=n.split('/')[-1]
    if n in PWR or 'HOST_5V' in n or 'VCCAUX' in n or s.startswith('BAT') or s.endswith('_SEL') and n!='BASE_SEL':return '电源'
    for t,g in (('SDRAM','内存'),('FLASH','闪存'),('CLK_50M','50 MHz'),('PAR_','PARLIO'),('_DP','USB'),('_DM','USB'),('SD_','TF'),('TF_','TF'),('AIN','模拟')):
        if t in s:return g
    if any(q[2]=='U1' for q in N[n]) and any(q[2]=='J7' for q in N[n]):return 'FPGA 触点'
    return '其他'
W=[]
for n,P in N.items():
    if n!='GND':
        for a,b in mst(P):W.append((n,grp(n),a,b))
def cr(a,b,c,e):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b,c)*o(a,b,e)<0 and o(c,e,a)*o(c,e,b)<0
G=collections.defaultdict(list)
for w in W:G[w[1]].append(w)
print('== 飞线（不含 GND）');
for g,L in sorted(G.items()):
    l=[d(w[2],w[3]) for w in L];x=sum(cr(a[2],a[3],b[2],b[3]) for a,b in itertools.combinations(L,2) if a[0]!=b[0]);m=max(L,key=lambda w:d(w[2],w[3]))
    print(f'{g}\t网络{len({w[0] for w in L})}\t总长{sum(l):.0f}\t最长{max(l):.1f} {m[0]}\t组内交叉{x}')
sig=[w for w in W if w[1]!='电源'];print('信号之间总交叉',sum(cr(a[2],a[3],b[2],b[3]) for a,b in itertools.combinations(sig,2) if a[0]!=b[0]))
print('== 截面：穿过的信号飞线数')
for ax,vals in (('y',(4,6,8,9,24,26,30)),('x',(8,12,20,25,27.5,42,48,52,58))):
    i='xy'.index(ax)
    for v in vals:
        q=[w for w in sig if (w[2][i]-v)*(w[3][i]-v)<0];print(ax,'=',v,len(q),dict(collections.Counter(w[1] for w in q)))
print('== U1 扇出');u=F['U1'];B=[(p,k) for k,f in F.items() for p in f['pads'] if f['side']=='B' or p['drill']]
X=sorted({p['x'] for p in u['pads']});Y=sorted({p['y'] for p in u['pads']})
rad=.225
def hits(x,y,net):   # 过孔铜到背面异网焊盘 <0.10，或到孔
    r=[]
    for p,k in B:
        g=(math.hypot(x-p['x'],y-p['y'])-p['w']/2 if k=='U3' else math.hypot(max(0,abs(x-p['x'])-p['w']/2),max(0,abs(y-p['y'])-p['h']/2)))-rad
        if g<.1 and p['net']!=net:r.append(k)
    return r
def sites(p):return [(round(p['x']+a,3),round(p['y']+b,3)) for a in(-.4,.4) for b in(-.4,.4)]
need=[];ring=collections.Counter()
for p in u['pads']:
    if not p['net'] or p['net'].startswith('unconnected'):continue
    i,j=X.index(p['x']),Y.index(p['y']);r=min(i,j,15-i,15-j);p['r']=r
    ring[r,'电' if grp(p['net'])=='电源' else '信']+=1;need.append(p)
print('各圈（0 最外）',{r:(ring[r,'信'],ring[r,'电']) for r in range(8)},'信号,电源地')
def match(L):
    M={}
    def go(i,seen):
        for s in L[i][1]:
            if s in seen:continue
            seen.add(s)
            if s not in M or go(M[s],seen):M[s]=i;return True
        return False
    bad=[i for i in range(len(L)) if not go(i,set())];return bad
S=lambda p:[s for s in sites(p) if not hits(*s,p['net'])]
V=[p for p in need if p['r']>=2];L=[(p,S(p)) for p in V]
print('第 3 圈起要过孔的球',len(V),'；四个孔位全被背面焊盘挡住',[(p['n'],p['net'].split('/')[-1]) for p,s in L if not s]);print('匹配不到孔位',[(L[i][0]['n'],L[i][0]['net'].split('/')[-1]) for i in match(L)])
blk=collections.Counter(h for p,s in L for t in sites(p) for h in set(hits(*t,p['net'])));print('挡孔位的背面器件',blk.most_common(20))
A=[(p,S(p)) for p in need];print('全部球都打孔时匹配不到',len(match(A)),[(A[i][0]['n'],A[i][0]['net'].split('/')[-1]) for i in match(A)][:30])
print('== 去耦：电源脚到同网电容近端，焊盘中心距')
C=collections.defaultdict(list)
for k,f in F.items():
    if k[0]=='C' and k[1].isdigit():
        for p in f['pads']:C[p['net']].append((p['x'],p['y'],k,f['val']))
rows=[]
for k,f in F.items():
    if k[0] not in 'UX' :continue
    for p in f['pads']:
        n=p['net']
        if n!='GND' and grp(n)=='电源' or n in('OLED_VDD',):
            q=[c for c in C[n]]
            if q:c=min(q,key=lambda c:d((p['x'],p['y']),c));rows.append((round(d((p['x'],p['y']),c),2),k,p['n'],n.split('/')[-1],c[2],c[3],f['side']))
            else:rows.append((99,k,p['n'],n.split('/')[-1],'无','',f['side']))
by=collections.defaultdict(list)
for r in rows:by[r[1]].append(r)
for r in sorted(((max(v)) for v in by.values()),reverse=True)[:28]:print(*r)
print('U1 各电源网最远',{n:max(r for r in by['U1'] if r[3]==n)[:5] for n in {r[3] for r in by['U1']}})
print('== 已记的近端要求')
def dn(a,b):
    A={p['net'] for p in F[a]['pads']}&{p['net'] for p in F[b]['pads']}-{'GND'};return min(((round(d((p['x'],p['y']),(q['x'],q['y'])),2),p['net'].split('/')[-1]) for p in F[a]['pads'] for q in F[b]['pads'] if p['net']==q['net'] and p['net'] in A),default=None)
for a,b in (('R2016','U1'),('R2021','X1'),('R2030','U1'),('C3046','JF')):print(a,b,dn(a,b))
