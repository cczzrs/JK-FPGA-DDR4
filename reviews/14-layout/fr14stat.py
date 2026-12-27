"""统计试布副本。用法：KiCad 自带 python3 -B fr14stat.py 副本.kicad_pcb 映射.json 输出.svg
按类别数出连接总数和未布通数，列出未布通的网络、最挤的 5 mm 方格，并画出未布通的飞线。"""
import pcbnew,sys,json,math,collections
b=pcbnew.LoadBoard(sys.argv[1]);J=json.load(open(sys.argv[2]));b.BuildConnectivity();C=b.GetConnectivity()
cl={n:c for c,l in J['cls'].items() for n in l};o=b.GetDesignSettings().GetAuxOrigin();X=lambda v:((v.x-o.x)/1e6,(o.y-v.y)/1e6)
key=lambda i:i.m_Uuid.AsString();pads=collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname():pads[p.GetNetname()].append(p)
tot=collections.Counter();bad=collections.Counter();miss={};edges=[]
for n,ps in pads.items():
    if len(ps)<2:continue
    seen={};k=0
    for p in ps:
        if key(p) in seen:continue
        st=[p];seen[key(p)]=k
        while st:
            for q in C.GetConnectedItems(st.pop()):
                if key(q) not in seen:seen[key(q)]=k;st.append(q)
        k+=1
    c=cl.get(n.replace('{slash}','/'),cl.get(n,'?'));tot[c]+=len(ps)-1
    if k<2:continue
    bad[c]+=k-1;miss[n]=k-1;g=collections.defaultdict(list)
    for p in ps:g[seen[key(p)]].append(X(p.GetPosition()))
    inn=g.pop(0)
    while g:   # 每次接最近的一块
        d,h,a,z=min((math.dist(a,z),h,a,z) for h,l in g.items() for a in inn for z in l);edges.append((c,n,a,z));inn+=g.pop(h)
L=collections.Counter();W=collections.Counter()
for t in b.GetTracks():
    if t.GetClass()=='PCB_TRACK':L[b.GetLayerName(t.GetLayer())]+=t.GetLength()/1e6
    else:W['过孔']+=1
print('类别 连接 未布通 布通率')
for c in tot:print(c,tot[c],bad[c],f'{100*(1-bad[c]/tot[c]):.1f}%')
print('合计',sum(tot.values()),sum(bad.values()),f'{100*(1-sum(bad.values())/sum(tot.values())):.1f}%');print('各层长度',{k:round(v) for k,v in L.items()},dict(W))
print('未布通最多的网络',sorted(miss.items(),key=lambda x:-x[1])[:15])
G=collections.Counter();[G.update({(int(p[0]//5)*5,int(p[1]//5)*5):1}) for e in edges for p in e[2:]];print('最挤的 5 mm 方格（左下角）',G.most_common(8))
R=collections.Counter()
for f in b.GetFootprints():
    for p in f.Pads():
        q=X(p.GetPosition())
        for e in edges:
            if e[1]==p.GetNetname() and q in e[2:]:R[f.GetReference()]+=1
print('未布通端点最多的元件',R.most_common(12))
col=dict(usb='#c0f',hs='#e00',gnd='#080',pwr='#f80',sig='#06c');s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 71.6 47" width="1432"><rect width="69.6" height="45" fill="#fff" stroke="#000" stroke-width=".1"/>'
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox();x,y=X(q.GetCenter());w,h=q.GetWidth()/1e6,q.GetHeight()/1e6;s+=f'<rect x="{x-w/2:.2f}" y="{45-y-h/2:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{"#ccc" if f.IsFlipped() else "#aaa"}"/>'
for c,n,a,z in edges:s+=f'<path d="M{a[0]:.2f} {45-a[1]:.2f}L{z[0]:.2f} {45-z[1]:.2f}" stroke="{col.get(c,"#000")}" stroke-width=".08"/>'
open(sys.argv[3],'w').write(s+'</svg>')
