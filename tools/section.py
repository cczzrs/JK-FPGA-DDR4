"""Envelope check in the insertion plane. Millimetres; all x positions projected."""
from math import radians,cos,sin
from layout import OUT, H, G, placement
from interfaces import require


def section():
    p=placement()
    angle=G['insert_deg']
    pivot=4
    h=G['mating_plane_min']
    half=(G['thickness']+G['thickness_tolerance'])/2
    def point(y,z,t):
        return (y-pivot)*cos(t)-z*sin(t),h+(y-pivot)*sin(t)+z*cos(t)
    def cloud(deg):
        t=radians(deg)
        for r in p:
            z=half+r['max_z']
            for y in [r['y'],r['y']+r['h']]:
                yield point(y,z if r['side']=='F' else -z,t)
    allpoints=[q for i in range(round(angle*10)+1) for q in cloud(i/10)]
    gap=min(z for x,z in allpoints)
    ceiling=max(z for x,z in allpoints)
    require(gap>0,'base plane interference')
    print('ideal floor clearance %.2f mm, peak component projection %.2f mm'%(gap,ceiling))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1260 786" width="1260" height="786">',
         '<rect width="1260" height="786" fill="#f5f6f2"/><g font-family="Helvetica Neue,Arial,PingFang SC,sans-serif" fill="#10333b">']
    def label(x,y,content,sz=16,color='#10333b'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}">{content}</text>')
    def rect(x,y,w,l,col):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{l}" fill="{col}"/>')
    label(42,49,'JK  /  SO-DIMM 260     插入与锁定剖面',28)
    label(42,83,'所有横向位置投影在同一平面   ·   斜插 25°   ·   以金手指端内侧 4 mm 处为假设转轴',17)
    rect(30,492,1200,13,'#42676c')
    label(42,539,'底板表面  Z = 0',16)
    for deg in [angle,0]:
        def poly(y0,z0,y1,z1,fill):
            coordinates=[]
            for y,z in [(y0,z0),(y0,z1),(y1,z1),(y1,z0)]:
                x,e=point(y,z,radians(deg))
                coordinates.append('%.1f,%.1f'%(160+10.4*x,492-10.4*e))
            svg.append(f'<polygon points="{" ".join(coordinates)}" fill="{fill}" stroke="{fill}" stroke-width=".35"/>')
        for sign in [1,-1]:
            steps=round(2*H)
            for j in range(steps):
                limits=[r['max_z'] for r in p if r['y']<=j/2<r['y']+r['h'] and r['side']==('F' if sign==1 else 'B')]
                if limits:
                    # Envelopes consist of 0.5 mm-wide samples.
                    poly(j/2,sign*half,(j+1)/2,sign*(half+max(limits)),'#9ad5c6' if sign==1 else '#efa989')
        poly(0,-half,H,half,'#153942')
    rect(47,437,64,55,'#98abb1')
    label(45,417,'插座示意')
    label(851,158,'最高点约 %.1f mm'%ceiling,20)
    label(851,186,'尚未计入线缆、插头及操作空间')
    label(908,445,'锁定位置')
    label(42,592,'Z 方向核算   /   插槽中面最低 3.30 mm，板厚取上限 1.30 mm。',20)
    label(42,633,'板下名义余量  3.30 − 1.30 / 2 − 2.00 = %.2f mm。须再扣除焊锡、板翘和底板凸起。'%gap,18)
    label(42,684,'这是几何筛查。未模拟触点弹片、卡扣形变、插拔平移、实际转轴和底板器件。',17,'#9e3824')
    label(42,727,'板高超出常规内存条包络。需用目标插座、载板及 1.2 mm 等厚样片实配，核查悬臂与固定。',17,'#9e3824')
    svg.append('</g></svg>')
    (OUT/'section.svg').write_text('\n'.join(svg)+'\n')


if __name__=='__main__':
    section()
