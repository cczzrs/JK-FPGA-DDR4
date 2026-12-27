"""用法（项目根目录）：u1caps.py 最远mm 允许盘中孔0/1 秒。先运行 route14dump.py。会覆盖 u1caps.json。
U1 下 21 颗 100 nF：中心落在过孔格上，两焊盘各压一个孔位。求每个要孔的球都有孔位，且电容离球近。"""
import json,csv,math,re,sys,itertools,collections
from ortools.sat.python import cp_model
F=json.load(open('build/14/s4.json'));u=F['U1'];cx,cy=u['x'],u['y']
B={r['ref']:r for r in csv.DictReader(open('design/bom.csv',encoding='utf-8-sig'))}
X=sorted({p['x'] for p in u['pads']});Y=sorted({p['y'] for p in u['pads']});ball={p['n']:p for p in u['pads']}
ring=lambda p:min(X.index(p['x']),Y.index(p['y']),15-X.index(p['x']),15-Y.index(p['y']))
need=[p for p in u['pads'] if p['net'] and not p['net'].startswith('unconn') and ring(p)>=2]
S=[(i,j) for i in range(15) for j in range(15)];xy=lambda s:(round(X[0]+.4+.8*s[0],3),round(Y[0]+.4+.8*s[1],3))
# 电容位：a=0 横放，中心在两孔之间；d=+1 电源焊盘在右/上。允许偏离格点 0.05 mm 以内，不影响孔位
C=[f'C{2000+i}' for i in range(21)];tgt={c:ball[B[c]['role'].split()[0][3:]] for c in C};LIM=float(sys.argv[1]);VIP=int(sys.argv[2]);SEC=float(sys.argv[3])
pos=[(a,i,j,d) for a in(0,1) for i in range(15) for j in range(15) for d in(1,-1) if (i<14 if a==0 else j<14)]
def geo(q):
    a,i,j,d=q;x,y=xy((i,j));x+=.4*(a==0);y+=.4*(a==1);s=((i,j),(i+1,j) if a==0 else (i,j+1));pw,gn=(s[1],s[0]) if d>0 else s
    return x,y,pw,gn,(x+.48*d*(a==0),y+.48*d*(a==1))
G={q:geo(q) for q in pos};m=cp_model.CpModel();z={}
net={c:tgt[c]['net'] for c in C}
for c in C:
    for q in pos:
        d=math.dist(G[q][4],(tgt[c]['x'],tgt[c]['y']))
        if d<=LIM:z[c,q]=m.NewBoolVar('');z[c,q].d=d
    m.AddExactlyOne(z[c,q] for q in pos if (c,q) in z)
# 间距 0.30：占位 1.52×0.62
occ=collections.defaultdict(list)
for (c,q),v in z.items():occ[q[:3]].append(v)
u3={k:m.NewBoolVar('') for k in occ}
for k,v in occ.items():m.Add(sum(v)==u3[k])
def gap(a,b):
    xa,ya=G[(*a,1)][:2];xb,yb=G[(*b,1)][:2];w=lambda t:(1.52,.62) if t[0]==0 else (.62,1.52);p,q=w(a),w(b)
    return math.hypot(max(0,abs(xa-xb)-(p[0]+q[0])/2),max(0,abs(ya-yb)-(p[1]+q[1])/2))
ks=list(occ)
for i,a in enumerate(ks):
    for b in ks[i+1:]:
        if gap(a,b)<.2999:m.AddBoolOr(u3[a].Not(),u3[b].Not())
# 孔位分配
use=collections.defaultdict(list);A={};miss=[]
cover=collections.defaultdict(list)   # 孔位 → (电容变量, 该焊盘网络)
for (c,q),v in z.items():cover[G[q][2]].append((v,net[c]));cover[G[q][3]].append((v,'GND'))
vip=[]
for k,p in enumerate(need):
    i,j=X.index(p['x']),Y.index(p['y']);o=[]
    for s in((i-1,j-1),(i-1,j),(i,j-1),(i,j)):
        if not(0<=s[0]<15 and 0<=s[1]<15):continue
        v=A[k,s]=m.NewBoolVar('');o.append(v);use[s].append(v)
        bad=[w for w,n in cover[s] if n!=p['net'] or not VIP];same=[w for w,n in cover[s] if n==p['net'] and VIP]
        if bad:m.Add(sum(bad)+v<=1)
        if same:
            t=m.NewBoolVar('');m.Add(t>=v+sum(same)-1);vip.append(t)
    b=m.NewBoolVar('');miss.append(b);m.AddExactlyOne(o+[b])
for s,v in use.items():m.AddAtMostOne(v)
m.Minimize(2000*sum(miss)+30*sum(vip)+sum(round(100*v.d)*v for v in z.values()))
s=cp_model.CpSolver();s.parameters.max_time_in_seconds=SEC;s.parameters.num_workers=4;st=s.Solve(m)
print(LIM,'盘中孔允许' if VIP else '不允许盘中孔',s.StatusName(st),end=' ')
if st in(2,4):
    out={c:[round(G[q][0],3),round(G[q][1],3),q[0],q[3]] for (c,q),v in z.items() if s.Value(v)};D={c:v.d for (c,q),v in z.items() if s.Value(v)}
    print('缺孔位的球',[need[i]['n'] for i,b in enumerate(miss) if s.Value(b)],'盘中孔',sum(s.Value(t) for t in vip),'电容到球 平均 %.2f 最远 %.2f'%(sum(D.values())/21,max(D.values())))
    json.dump(dict(caps=out,via={need[k]['n']:xy(t) for (k,t),v in A.items() if s.Value(v)}),open('reviews/14-layout/u1caps.json','w'))
