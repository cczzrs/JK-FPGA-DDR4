"""核对 PCB 与 placement.csv、edge.csv、布局投影和网表。只读。由 check_pcb.sh 调用。
第一段（系统 python3）导出布局脚本算出的焊盘位置；第二段（KiCad python3）逐项比对。"""
import sys,json,csv,math,collections
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];B=R/'build/14'
if sys.argv[1]=='export':
    sys.path.insert(0,str(D));from setup14 import XY,BASE,pad,read
    pos={r['ref']:(r['side'],float(r['cx']),float(r['cy']),int(r['kicad_angle_deg'])) for r in read(R/'design/placement.csv')}
    n=collections.Counter((r['ref'],r['pin']) for r in read(D.parent/'04-layout/lands.csv'))
    json.dump({f'{k}.{p}':pad(pos,k,p) for b,p in XY for k in [b]+[x for x,y in BASE.items() if y==b] if k in pos and n[b,p]<2},open(B/'pads.json','w'));sys.exit()
import pcbnew,re
import xml.etree.ElementTree as E
b=pcbnew.LoadBoard(sys.argv[2]);o=b.GetDesignSettings().GetAuxOrigin();mm=lambda v:((v.x-o.x)/1e6,(o.y-v.y)/1e6);bad=[]
P={r['ref']:r for r in csv.DictReader(open(R/'design/placement.csv',encoding='utf-8-sig'))};X=json.load(open(B/'pads.json'));F={f.GetReference():f for f in b.GetFootprints()}
if set(F)!=set(P)|{'J7'} or len(F)!=len(b.GetFootprints()):bad.append(('位号',sorted(set(F)^(set(P)|{'J7'}))))
# 换过封装、旧焊盘表不再适用的：只比外框
LONG={'J1':.52,'J2':.52,'U105':.151}   # 实际焊盘比布局占位长，已记入 next-steps.md
OLD={'U105','U113','U114','J1','J2','J6','SW1','U117'};cnt=collections.Counter()
for k,p in P.items():
    f=F[k]
    if f.IsFlipped()!=(p['side']=='B'):bad.append((k,'面不符'))
    e=[(a.GetNumber(),mm(a.GetPosition())) for a in f.Pads() if k not in OLD and f'{k}.{a.GetNumber()}' in X]
    for n,v in e:
        cnt['焊盘']+=1;d=math.dist(v,X[f'{k}.{n}'])
        if d>.03:bad.append((k,n,'与布局投影差 %.3f'%d))
    bb=[a.GetBoundingBox() for a in f.Pads()];l=min(mm(x.GetOrigin())[0] for x in bb);r=max(mm(x.GetEnd())[0] for x in bb);u=max(mm(x.GetOrigin())[1] for x in bb);d=min(mm(x.GetEnd())[1] for x in bb)
    v=[float(p[t]) for t in('x_min','y_min','x_max','y_max')];over=max(v[0]-l,v[1]-d,r-v[2],u-v[3])
    if over>LONG.get(k,.011):bad.append((k,'焊盘超出占位 %.3f'%over))
    w,h,ew,eh=r-l,u-d,v[2]-v[0],v[3]-v[1]
    if abs(ew-eh)>.3 and abs(w-h)>.3 and (ew>eh)!=(w>h):bad.append((k,'长短边方向不符'))
for r in csv.DictReader(open(R/'design/edge.csv',encoding='utf-8-sig')):
    a=[a for a in F['J7'].Pads() if a.GetNumber()==r['pin']];x,y=mm(a[0].GetPosition());cnt['触点']+=1
    if len(a)!=1 or math.dist((x,y),(float(r['x_mm']),float(r['y_mm'])))>.001 or a[0].IsOnLayer(pcbnew.F_Cu)!=(r['side']=='F'):bad.append(('J7',r['pin']))
N={(x.get('ref'),x.get('pin')):n.get('name') for n in E.parse(B/'net.xml').iter('net') for x in n.iter('node')};seen=set()
for k,f in F.items():
    for a in f.Pads():
        n=a.GetNumber()
        if n:
            seen.add((k,n))
            if a.GetNetname().replace('{slash}','/')!=N.get((k,n)):bad.append((k,n,a.GetNetname(),N.get((k,n))))
        elif a.GetNetname():bad.append((k,'无号焊盘带网络'))
miss={x for x in set(N)-seen if x[0]!='RT1000'}   # 板外热敏电阻
if miss:bad.append(('网表里有、板上没有',sorted(miss)[:9]))
c=b.GetBoardEdgesBoundingBox();q=pcbnew.SHAPE_POLY_SET();ok=b.GetBoardPolygonOutlines(q,False)
print('封装',len(F),'对照焊盘',cnt['焊盘'],'触点',cnt['触点'],'逐脚网络',len(seen),'铜层',b.GetCopperLayerCount(),'板厚',b.GetDesignSettings().GetBoardThickness()/1e6)
print('板框闭合',ok,'外形',[round(v/1e6-.05,3) for v in(c.GetWidth(),c.GetHeight())],'轮廓',q.OutlineCount(),'孔',q.HoleCount(0) if q.OutlineCount() else None)
if not ok or q.OutlineCount()!=1 or q.HoleCount(0)!=2:bad.append(('板框',))
print('不符',len(bad));[print('  ',*x) for x in bad[:60]];sys.exit(bool(bad))
