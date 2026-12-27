"""U1 扇出：第 3 圈起的球和外两圈的电源、地球，各打一个 0.20/0.45 mm 过孔，用短斜线连到球。孔位优先用 u1caps.json。
用法（项目根目录）：KiCad 自带 python3 -B fan14.py 输入.kicad_pcb 输出.kicad_pcb。板上已有走线时拒绝运行。"""
import pcbnew,json,math,sys
from pathlib import Path
D=Path(__file__).resolve().parent;b=pcbnew.LoadBoard(sys.argv[1]);assert not list(b.GetTracks()),'板上已有走线'
o=b.GetDesignSettings().GetAuxOrigin();mm=lambda v:(round((v.x-o.x)/1e6,4),round((o.y-v.y)/1e6,4));V=lambda x,y:pcbnew.VECTOR2I(o.x+pcbnew.FromMM(x),o.y-pcbnew.FromMM(y))
F={f.GetReference():f for f in b.GetFootprints()};J=json.load(open(D/'u1caps.json'));u=[(p.GetNumber(),p.GetNet(),*mm(p.GetPosition())) for p in F['U1'].Pads()]
X=sorted({p[2] for p in u});Y=sorted({p[3] for p in u});ring=lambda p:min(X.index(p[2]),15-X.index(p[2]),Y.index(p[3]),15-Y.index(p[3]))
B=[]   # 会挡过孔的铜：背面焊盘和插件焊盘，U1 自己的球在正面另查
for k,f in F.items():
    for p in f.Pads():
        if k!='U1' and (p.IsOnLayer(pcbnew.B_Cu) or p.GetDrillSize().x):
            q=p.GetBoundingBox();c=mm(q.GetCenter());B.append((*c,q.GetWidth()/2e6,q.GetHeight()/2e6,p.GetNetname()))
free=lambda s,n:all(math.hypot(max(0,abs(s[0]-x)-w),max(0,abs(s[1]-y)-h))-.225>=.1-1e-6 or m==n for x,y,w,h,m in B if abs(s[0]-x)<5 and abs(s[1]-y)<5)
pw=lambda n:n in('GND','FPGA_1V1','FPGA_3V3','FPGA_2V5') or 'VCCAUX' in n
need=[p for p in u if p[1].GetNetname() and not p[1].GetNetname().startswith('unconnected') and (ring(p)>=2 or pw(p[1].GetNetname()))]
S={p[0]:[s for s in ((round(p[2]+a,3),round(p[3]+c,3)) for a in(-.4,.4) for c in(-.4,.4)) if free(s,p[1].GetNetname())] for p in need};M={}
for n,s in J['via'].items():
    s=tuple(round(v,3) for v in s);assert s in S[n],('孔位失效',n,s);M[s]=n
def go(n,seen):
    for s in S[n]:
        if s in seen:continue
        seen.add(s)
        if s not in M or go(M[s],seen):M[s]=n;return True
    return False
bad=[p[0] for p in need if p[0] not in M.values() and not go(p[0],set())];P={p[0]:p for p in u}
for s,n in M.items():
    _,net,x,y=P[n];w=.2 if pw(net.GetNetname()) else .107
    v=pcbnew.PCB_VIA(b);v.SetPosition(V(*s));v.SetDrill(pcbnew.FromMM(.2));v.SetWidth(pcbnew.FromMM(.45));v.SetNet(net);b.Add(v)
    t=pcbnew.PCB_TRACK(b);t.SetStart(V(x,y));t.SetEnd(V(*s));t.SetWidth(pcbnew.FromMM(w));t.SetLayer(pcbnew.F_Cu);t.SetNet(net);b.Add(t)
# 四周都被背面焊盘挡住的外圈球：先到四球中心，再沿球间通道引到 U1 外侧打孔
A=[(*mm(p.GetPosition()),p.GetBoundingBox().GetWidth()/2e6,p.GetBoundingBox().GetHeight()/2e6,p.GetNetname(),k) for k,f in F.items() for p in f.Pads() if p.IsOnLayer(pcbnew.F_Cu)]
def clr(x,y,r,n):   # 正面：线或孔的边到异网焊盘
    return all(m==n or math.hypot(max(0,abs(x-px)-(0 if k=='U1' else w)),max(0,abs(y-py)-(0 if k=='U1' else h)))-(w if k=='U1' else 0)-r>=(.165 if k=='U1' else .1)-1e-6 for px,py,w,h,m,k in A if abs(x-px)<5 and abs(y-py)<5)
seg=[];via=[(s,P[n][1].GetNetname()) for s,n in M.items()];cx,cy=(X[0]+X[-1])/2,(Y[0]+Y[-1])/2;left=[]
for n in bad:
    _,net,x,y=P[n];g=net.GetNetname();best=None
    for a in(-.4,.4):
        for c in(-.4,.4):
            q=(round(x+a,3),round(y+c,3))
            for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
                if (q[0]-cx)*dx+(q[1]-cy)*dy<4.5:continue
                for k in range(0,41):
                    e=(round(q[0]+dx*k*.05,3),round(q[1]+dy*k*.05,3));pts=[(x+(q[0]-x)*i/8,y+(q[1]-y)*i/8) for i in range(9)]+[(q[0]+(e[0]-q[0])*i/20,q[1]+(e[1]-q[1])*i/20) for i in range(21)]
                    if not(free(e,g) and clr(*e,.225,g)) or any(math.dist(e,s)<.4 or (m!=g and math.dist(e,s)<.54) for s,m in via):continue
                    if all(clr(*z,.075,g) and all(m==g or math.dist(z,s)>=.39 for s,m in via) and all(m==g or min(math.dist(z,w) for w in o_)>=.24 for m,o_ in seg) for z in pts):
                        l=math.dist((x,y),q)+math.dist(q,e)
                        if best is None or l<best[0]:best=(l,q,e,pts)
                    break
    if not best:left.append(n);continue
    l,q,e,pts=best;seg.append((g,pts));via.append((e,g));v=pcbnew.PCB_VIA(b);v.SetPosition(V(*e));v.SetDrill(pcbnew.FromMM(.2));v.SetWidth(pcbnew.FromMM(.45));v.SetNet(net);b.Add(v)
    for s1,s2 in(((x,y),q),(q,e)):
        if s1!=s2:tr=pcbnew.PCB_TRACK(b);tr.SetStart(V(*s1));tr.SetEnd(V(*s2));tr.SetWidth(pcbnew.FromMM(.15));tr.SetLayer(pcbnew.F_Cu);tr.SetNet(net);b.Add(tr)
    print('引出',n,g,'长 %.2f mm'%l)
bad=left
inpad=sum(any(abs(s[0]-x)<w and abs(s[1]-y)<h for x,y,w,h,m in B) for s in M)
print('要孔的球',len(need),'已打孔',len(M),'没有孔位',bad,'孔心落在背面焊盘上',inpad);b.BuildConnectivity();pcbnew.SaveBoard(sys.argv[2],b,True)
