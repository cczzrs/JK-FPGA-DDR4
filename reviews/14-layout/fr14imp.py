"""把 Freerouting 的 .ses 导入 PCB 副本。用法：KiCad 自带 python3 -B fr14imp.py 输入.kicad_pcb 映射.json 结果.ses 输出.kicad_pcb [L4 铺的网络]
板上原有的走线和过孔保留，重复的不再加。加 L2、L5 地平面和 L4 铺铜并填充。"""
import pcbnew,sys,json,re,math,collections
b=pcbnew.LoadBoard(sys.argv[1]);J=json.load(open(sys.argv[2]));back={v:k for k,v in J['ids'].items()};t=open(sys.argv[3],encoding='utf-8').read()
NI={str(n).replace('{slash}','/'):b.GetNetsByName()[n] for n in b.GetNetsByName().keys()};nets={i:NI[n.replace('{slash}','/')] for i,n in back.items()}
i=t.index('(network_out');res=re.search(r'\(resolution (\w+) (\d+)\)',t[t.index('(routes'):]);k=dict(um=1000,mil=25400)[res[1]]/int(res[2]);P=lambda x,y:pcbnew.VECTOR2I(round(float(x)*k),round(-float(y)*k))
key=lambda a,c,l:(l,*sorted(((a.x//1000,a.y//1000),(c.x//1000,c.y//1000))));near=lambda v:(round(v.x/1000),round(v.y/1000))
hv={(near(x.GetPosition())) for x in b.GetTracks() if x.GetClass()=='PCB_VIA'};ht={(x.GetLayer(),*sorted((near(x.GetStart()),near(x.GetEnd())))) for x in b.GetTracks() if x.GetClass()=='PCB_TRACK'};n=collections.Counter();cur=None
for m in re.finditer(r'\(net (\S+)|\(path (\S+) (\d+)([^()]*)\)|\(via ("[^"]*"|\S+)\s+(-?[\d.]+)\s+(-?[\d.]+)',t[i:]):
    if m[1]:cur=nets.get(m[1].strip('"'));continue
    if m[2]:
        q=[float(v) for v in m[4].split()];pt=[P(*q[z:z+2]) for z in range(0,len(q),2)];l=b.GetLayerID(m[2].strip('"'))
        for a,c in zip(pt,pt[1:]):
            if a==c or (l,*sorted((near(a),near(c)))) in ht:continue
            x=pcbnew.PCB_TRACK(b);x.SetStart(a);x.SetEnd(c);x.SetWidth(round(int(m[3])*k));x.SetLayer(l);x.SetNet(cur);b.Add(x);n['走线']+=1;n['长度 mm']+=math.hypot(a.x-c.x,a.y-c.y)/1e6
    else:
        p=P(m[6],m[7])
        if near(p) in hv:continue
        x=pcbnew.PCB_VIA(b);x.SetPosition(p);x.SetDrill(pcbnew.FromMM(.2));x.SetWidth(pcbnew.FromMM(.45));x.SetNet(cur);b.Add(x);hv.add(near(p));n['过孔']+=1
o=b.GetDesignSettings().GetAuxOrigin();V=lambda x,y:pcbnew.VECTOR2I(o.x+pcbnew.FromMM(x),o.y-pcbnew.FromMM(y))
for l,g in((pcbnew.In1_Cu,'GND'),(pcbnew.In3_Cu,sys.argv[5] if len(sys.argv)>5 else 'GND'),(pcbnew.In4_Cu,'GND')):
    z=pcbnew.ZONE(b);z.SetLayer(l);z.SetNet(NI[g]);z.SetLocalClearance(pcbnew.FromMM(.1));z.SetMinThickness(pcbnew.FromMM(.1));z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL);z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS);q=z.Outline();q.NewOutline()
    for x,y in((.3,4.2),(69.3,4.2),(69.3,44.7),(.3,44.7)):q.Append(V(x,y))
    b.Add(z)
b.BuildConnectivity();pcbnew.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity();C=b.GetConnectivity()
print({a:round(c) for a,c in n.items()},'KiCad 未连接',C.GetUnconnectedCount(True));pcbnew.SaveBoard(sys.argv[4],b,True)
