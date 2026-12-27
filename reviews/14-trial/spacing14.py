"""按 JLCPCB 贴片最小间距推荐表（2026-09-08 版）量器件外沿间距，外沿取本体与焊盘的外侧。只读。
用法：KiCad 自带 python3 -B spacing14.py 板.kicad_pcb 输出.csv
https://jlcpcb.com/help/article/minimum-spacing-for-smd-components"""
import pcbnew,sys,csv,collections,itertools
K=['0402','0603','0805','1206','QFN','QFP','SOP','SOT','BGA'];U=[[.15,.18,.18,.25,1,.5,.4,.2,1],[.18,.18,.25,1,.5,.4,.2,1],[.18,.25,1,.5,.4,.2,1],[.35,1,.5,.4,.2,1],[1,1,1,1,1.5],[1.25,1.25,1,1.5],[.5,.4,1],[.4,1],[2]]
L={frozenset((K[i],K[i+j])):v for i,r in enumerate(U) for j,v in enumerate(r)}
def kind(n):   # 表里没有的封装（USB、TF 卡座、开关、模组、电感等）不判
    for k,s in (('BGA','BGA'),('QFP','QFP'),('0402','_0402'),('0603','_0603'),('0805','_0805'),('1206','_1206')):
        if s in n:return k
    if 'SOT-' in n or 'SOT_' in n:return 'SOT'
    if any(s in n for s in('QFN','SON','RSV','RSW','RPW','DLA','DMQ')):return 'QFN'
b=pcbnew.LoadBoard(sys.argv[1]);T=pcbnew.ToMM;I=[];no=collections.Counter()
for f in b.GetFootprints():
    n=f.GetFPIDAsString().split(':')[-1];k=kind(n)
    if not k:no[n]+=1;continue
    fab=pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab;B=[p.GetBoundingBox() for p in f.Pads()]+[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==fab and g.GetClass()=='PCB_SHAPE']
    I.append((f.GetReference(),k,f.IsFlipped(),min(T(x.GetLeft()) for x in B),min(T(x.GetTop()) for x in B),max(T(x.GetRight()) for x in B),max(T(x.GetBottom()) for x in B)))
R=[]
for a,c in itertools.combinations(I,2):
    if a[2]!=c[2]:continue
    dx=max(a[3]-c[5],c[3]-a[5],0);dy=max(a[4]-c[6],c[4]-a[6],0);g=(dx*dx+dy*dy)**.5;m=L[frozenset((a[1],c[1]))]
    if g<m-.005:R.append((a[0],c[0],'/'.join(sorted((a[1],c[1]))),'背' if a[2] else '正',round(g,3),m))
R.sort(key=lambda r:(r[2],r[4]));csv.writer(open(sys.argv[2],'w',encoding='utf-8-sig')).writerows([('器件1','器件2','类别','面','实际mm','推荐mm')]+R)
q=collections.defaultdict(list)
for r in R:q[r[2]].append(r[4])
print('已判器件',len(I),'低于推荐值',len(R),'对');[print(' ',k,len(v),'对，最小',min(v),'推荐',L[frozenset(k.split('/'))]) for k,v in q.items()];print('未判封装',dict(no))
