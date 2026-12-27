"""由网表、placement.csv 和 JK14.pretty 生成未布线的 PCB。只用一次：目标已存在时拒绝覆盖。
用法：KiCad 自带 python3 -B pcb14.py 输出.kicad_pcb     先运行 check_sch.sh 得到 build/14/net.xml"""
import pcbnew,csv,sys,json
from pathlib import Path
import xml.etree.ElementTree as E
D=Path(__file__).resolve().parent;R=D.parents[1];OUT=Path(sys.argv[1]);assert not OUT.exists(),'目标已存在，不覆盖'
G=json.load(open(R/'hardware/mechanical/geometry.json'));W,H=G['width'],45.;X0,Y0=100.,100.   # 板左下角在图纸上的位置，同时作坐标原点
V=lambda x,y:pcbnew.VECTOR2I(pcbnew.FromMM(round(X0+x,6)),pcbnew.FromMM(round(Y0-y,6)))
P={r['ref']:r for r in csv.DictReader(open(R/'design/placement.csv',encoding='utf-8-sig'))}
# placement.csv 角度 → KiCad 角度。这些封装的 KiCad 图形比布局占位多转 90°，两个可选方向中取飞线短的一个
TURN={90:'D1090 U111 Q1110 Q1112 Q1140 Q1250 U1022 U1061',270:'D1096 D1111 D2010 D2011 Q1100 Q1111 Q1113 Q1150 U109 U112 U117 U1000 U1020 U1021 U1040',
 180:'U3 U4'}   # U3、U4 的布局飞线按翻面前的角度记，KiCad 背面角度差 180°
TURN={k:a for a,s in TURN.items() for k in s.split()}
SHIFT={'J3':(0,-.25),'J6':(0,-.6),'SW5':(0,-3)}   # 封装原点相对占位中心，见 setup14.py 的 BASEOFF 和 SW5 转轴
b=pcbnew.CreateEmptyBoard();b.SetCopperLayerCount(6);s=b.GetDesignSettings();s.SetBoardThickness(pcbnew.FromMM(1.2));s.SetAuxOrigin(V(0,0));s.SetGridOrigin(V(0,0))
# ---- 板框 ----
def edge(kind,*p):
    e=pcbnew.PCB_SHAPE(b,kind);e.SetLayer(pcbnew.Edge_Cuts);e.SetWidth(pcbnew.FromMM(.05))
    if kind==pcbnew.SHAPE_T_ARC:e.SetArcGeometry(*[V(*q) for q in p])
    elif kind==pcbnew.SHAPE_T_CIRCLE:e.SetCenter(V(*p[0]));e.SetEnd(V(*p[1]))
    else:e.SetStart(V(*p[0]));e.SetEnd(V(*p[1]))
    b.Add(e)
k,r=G['key_x'],G['key_width']/2;ky=G['key_depth']-r;ly,lh,ld,lr=G['latch_y'],G['latch_width']/2,G['latch_depth_assumed'],G['latch_radius_assumed'];q=lr*(1-.5**.5);S,A=pcbnew.SHAPE_T_SEGMENT,pcbnew.SHAPE_T_ARC
def side(m):   # 一侧的倒角与卡口，m 把左侧坐标映到该侧
    p=[(.2,0),(0,.2),(0,ly-lh),(ld-lr,ly-lh),(ld,ly-lh+lr),(ld,ly+lh-lr),(ld-lr,ly+lh),(0,ly+lh),(0,H)];mid={3:(ld-q,ly-lh+q),5:(ld-q,ly+lh-q)}
    for i in range(8):edge(*((A,m(p[i]),m(mid[i]),m(p[i+1])) if i in mid else (S,m(p[i]),m(p[i+1]))))
side(lambda p:p);side(lambda p:(W-p[0],p[1]))
edge(S,(0,H),(W,H));edge(S,(.2,0),(k-r,0));edge(S,(k-r,0),(k-r,ky));edge(A,(k-r,ky),(k,ky+r),(k+r,ky));edge(S,(k+r,ky),(k+r,0));edge(S,(k+r,0),(W-.2,0))
for x in (G['hole_x'],W-G['hole_x']):edge(pcbnew.SHAPE_T_CIRCLE,(x,G['hole_y']),(x+G['hole_d']/2,G['hole_y']))
# ---- 网络与封装 ----
t=E.parse(R/'build/14/net.xml');net={};N={}
for n in t.iter('net'):
    m=n.get('name');m=m if m[0]=='/' else m.replace('/','{slash}')   # KiCad 内部把脚名里的斜杠写成 {slash}
    i=N[m]=pcbnew.NETINFO_ITEM(b,m);b.Add(i)
    for x in n.iter('node'):net[x.get('ref'),x.get('pin')]=i
done=set()
for c in t.iter('comp'):
    fp=c.findtext('footprint');k=c.get('ref')
    if not fp:continue
    f=pcbnew.FootprintLoad(str(R/'design/kicad/JK14.pretty'),fp.split(':')[1]);f.SetFPID(pcbnew.LIB_ID(*fp.split(':')));f.SetReference(k);f.SetValue(c.findtext('value'));b.Add(f)
    f.SetPath(pcbnew.KIID_PATH(c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0]))
    pr={p.get('name'):p.get('value') for p in c.findall('property')};f.SetSheetname(pr['Sheetname']);f.SetSheetfile(pr['Sheetfile']);f.SetDNP('dnp' in pr)
    f.SetExcludedFromBOM('exclude_from_bom' in pr)
    for n in ('Datasheet','MPN','用途'):
        v=next((x.text or '' for x in c.iter('field') if x.get('name')==n),None)
        if v is not None:
            f.SetField(n,v);g=f.GetField(n);g.SetVisible(False);g.SetLayer(pcbnew.F_Fab)
    if k=='J7':f.SetPosition(V(W/2,0))
    else:
        p=P[k];dx,dy=SHIFT.get(k,(0,0))
        if p['side']=='B':f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(V(float(p['cx'])+dx,float(p['cy'])+dy));f.SetOrientationDegrees(int(p['kicad_angle_deg'])+TURN.get(k,0))
    for a in f.Pads():
        if a.GetNumber():a.SetNet(net[k,a.GetNumber()])
    done.add(k)
assert done==set(P)|{'J7'},done^(set(P)|{'J7'})
b.BuildConnectivity();pcbnew.SaveBoard(str(OUT),b,True);print('封装',len(done),'网络',len(N),OUT)
