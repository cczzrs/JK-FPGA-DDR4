"""Mechanical trial. Datum (0,0) = lower left as viewed from component side."""
from itertools import combinations
from math import cos, sin, radians
from html import escape
from interfaces import G, HW, records, require, interfaces

W,H=G['width'],G['height']
OUT=HW/'mechanical'
COLORS=dict(rf='#9ed3eb',core='#a7e0c9',analog='#ffd697',port='#c5caff',power='#ffc1b6',ui='#f0edda',led='#a0d7da')


def placement():
    parts=records('hardware/mechanical/placement.csv')
    for r in parts:
        for k in ('x','y','w','h','max_z'):
            r[k]=float(r[k])
    return parts


def verify(parts,rows):
    require(len(set(p['ref'] for p in parts))==len(parts),'duplicate ref')
    for a,b in combinations(parts,2):
        if a['side']!=b['side']: continue
        require(any(a[k]+a[size]<=b[k] or b[k]+b[size]<=a[k] for k,size in [('x','w'),('y','h')]),
                'overlap '+a['ref']+' '+b['ref'])
    gap=G['mating_plane_min']-(G['thickness']+G['thickness_tolerance'])/2
    worst=100
    for p in parts:
        x,y,w,h,z=(p[i] for i in ['x','y','w','h','max_z'])
        side=G['latch_side_keepout'] if y<G['latch_keepout_to'] else 0
        require(x>=side and x+w<=W-side and y>=G['socket_edge_keepout'] and y+h<=H,p['ref']+' keepout')
        require(p['side'] in ('F','B') and w*h*z>0,p['ref'])
        if p['side']=='B':
            require(z<=G['bottom_limit_assumed'],p['ref']+' height')
            # Lower inboard corner swept around an ideal pivot at y=4 mm.
            for i in range(round(10*G['insert_deg'])+1):
                t=radians(i/10)
                clearance=G['mating_plane_min']+(y-4)*sin(t)-((G['thickness']+G['thickness_tolerance'])/2+z)*cos(t)
                require(clearance>0,p['ref']+' floor')
                worst=min(worst,clearance)
    require(abs(worst-(gap-max(p['max_z'] for p in parts if p['side']=='B')))<1e-6,'pivot')
    for i in range(130):
        require(abs(float(rows[2*i+1]['x_mm'])-float(rows[2*i]['x_mm'])-.25)<1e-6,'offset')
    for n,x in [(1,1.425),(2,1.675),(115,29.925),(116,30.175),(117,32.425),(118,32.675),(259,67.925),(260,68.175)]:
        require(float(rows[n-1]['x_mm'])==x, 'independent drawing check on '+str(n))
    facts=[]
    for s in 'FB':
        area=sum(p['w']*p['h'] for p in parts if p['side']==s)
        facts.append(f'{s} {area:.1f} mm²')
    print(f'{len(parts)} trial envelopes checked. '+', '.join(facts)+f', min ideal floor gap {worst:.2f} mm')
    return worst


def draw(parts,rows):
    s=8.4
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 990" width="1440" height="990">',
         '<rect width="1440" height="990" fill="#f5f6f2"/>',
         '<g font-family="Helvetica Neue,Arial,PingFang SC,sans-serif" fill="#102f38">']
    def txt(x,y,t,sz=14,weight=500,anchor="start",color="#102f38"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{escape(str(t))}</text>')
    def rect(x,y,w,h,c,r=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="{r}"/>')
    txt(63,54,'JK  /  FPGA',19,700)
    txt(63,99,'SO-DIMM 260    ·    双面空间试排',32,700)
    txt(1370,53,'MECHANICAL  /  A0',17,600,'end')
    txt(1370,96,f'{W:.1f} × {H:.1f} mm     /     1.20 ± 0.10 mm',21,600,'end')
    y0=789
    for side,x0 in [('F',64),('B',786)]:
        tx=lambda x:x0+(x if side=='F' else W-x)*s
        ty=lambda y:y0-s*y
        def box(x,y,w,h,c,r=0):
            rect(min(tx(x),tx(x+w)),ty(y+h),s*w,s*h,c,r)
        txt(x0,156,'01   正面  ·  奇数脚' if side=='F' else '02   背面  ·  从背面观察',20,600)
        txt(x0+W*s,156,'FRONT' if side=='F' else 'REAR',15,600,'end','#59817f')
        box(0,0,W,H,'#123942',3)
        for x in (0,W-4):
            box(x,7.5,4,23,'#30545a')
        box(0,0,W,7.5,'#0e2e37')
        box(30.8,0,1,4,'#f5f6f2')
        for x in (0,W-1.7):
            box(x,18,1.7,4,'#f5f6f2',2)
        for x in (2,W-2):
            svg.append(f'<circle cx="{tx(x)}" cy="{ty(6)}" r="{.9*s}" fill="#f5f6f2"/>')
        for p in rows:
            if p['side']==side:
                box(float(p['x_mm'])-.175,.2,.35,2.55,'#ffcf70')
        for x,t in [(4,'1' if side=='F' else '2'),(28,'115' if side=='F' else '116'),(35,'117' if side=='F' else '118'),(65,'259' if side=='F' else '260')]:
            txt(tx(x),ty(4.2),t,11,600,'middle','#f6e6c3')
        for p in parts:
            if p['side']!=side:continue
            x,y,w,h=(p[k] for k in 'xywh')
            cx,cy=tx(x+w/2),ty(y+h/2)
            name,tag=p['label'],p['ref']
            fc=COLORS[p['kind']]
            if tag in ('D1','D2','D3'): fc={'D1':'#ff836d','D2':'#70dc91','D3':'#7eafff'}[tag]
            box(x,y,w,h,fc,3)
            if tag=='BT1':
                svg.append(f'<circle cx="{cx}" cy="{cy}" r="{s*6.25}" stroke="#925c55" fill="none" stroke-width="1.3"/>')
            size=min(15, w*s/(max(len(name),1)*.75),h*s*.48)
            if h>=6 and tag!=name:
                txt(cx,cy-5,tag,min(12,w*s/len(tag)*1.4),600,'middle','#40626a')
                txt(cx,cy+13,name,size,700,'middle')
            else:txt(cx,cy+size*.35,name,size,700,'middle')
    for i,(k,t) in enumerate([('core','FPGA 与存储'),('rf','无线与晶体'),('port','连接与切换'),('power','电源与储能'),('analog','模拟与音频'),('ui','人机接口')]):
        x=65+i*221
        rect(x,829,18,18,COLORS[k],3)
        txt(x+27,844,t,16,600)
    rect(64,871,1307,1,'#b3c3c4')
    txt(64,910,'工程试排   /   色块包含预留空间，非元件焊盘。插接区和卡扣区保留净空，背面按 2.0 mm 限高。',17)
    txt(64,948,'自定义 5 V 核心板   ·   严禁插入电脑内存槽   ·   未完成布线及连接器公差复核，禁止投板',17,700,'start','#9e3824')
    svg.append('</g></svg>')
    (OUT/'floorplan.svg').write_text('\n'.join(svg)+'\n')


if __name__=='__main__':
    parts=placement()
    rows=interfaces()
    verify(parts,rows)
    draw(parts,rows)
