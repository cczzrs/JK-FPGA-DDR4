"""Generate orthogonal step 2 inspection sheets in mm, with back mirrored once."""
from place14 import *
from html import escape as esc
import json
sys.path.insert(0,str(D.parent/'07-editor'))
import board,parts as art
from parts import n,rect,dot,label,marks,outline,use
P=refs(read(D/'placement.csv'));POS=load()
def at(x,y,html,more=''):return f'<g transform="translate({n(x)} {n(y)}){more}">{html}</g>'
def text(s,x,y,sz=1.08,c='#193739',anchor='start',b=550):
 return f'<text x="{n(x)}" y="{n(y+.345*sz)}" font-size="{n(sz)}" text-anchor="{anchor}" fill="{c}" font-weight="{b}">{esc(s)}</text>'
def facepos(k):
 r=P[k];x,y=float(r['cx']),float(r['cy'])
 return (x if r['side']=='F' else W-x,H-y)
def dashed(x,y,w,h,c,sw=.12):
 return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx=".1" stroke="{c}" fill="none" stroke-dasharray=".45 .28" stroke-width="{n(sw)}"/>'
defs={}
def model(v):
 if v not in defs:defs[v]='p'+str(len(defs))
 return f'<use xlink:href="#{defs[v]}"/>'
def pads(w,h,p,q):
 # Two-terminal envelope centred at package origin.
 return ''.join(rect(p*.32,q,'tin',.045,j*.34*p) for j in [-1,1])
def leads(w,h,p,q,t):
 if t==2:return pads(w,h,p,q)
 if t==0:return ''
 s=''
 if t in (3,5,6,14,16):
    for sign,num in [(-1,(t+1)//2),(1,t//2)]:
        for i in range(num):
            pitch=1.9 if t==3 and num==2 else .95 if t==5 and num==3 else (1.9 if t==5 else .95) if t in [3,5,6] else .5
            if t<=6 and w<2.5:pitch*=.65
            if num*pitch>w+1:pitch=w/num
            s+=rect(.28 if t>6 else .42,(q-h)/2+.11,'tin',.03,(i-(num-1)/2)*pitch,sign*((q+h)/4-.055))
    return s
 for axis in range(2):
    u,v=(w,h) if axis else (h,w)
    L=p if axis else q
    if L-u<.04:continue
    count=max(2,round(v/.55)-1)
    for sign in [-1,1]:
        for j in range(count):
            a=sign*(L+u-.12)/4;b=(j-(count-1)/2)*min(.52,v/(count+.15));t=(L-u)/2+.07
            s+=rect(t,.24,'tin',.024,a,b) if axis else rect(.24,t,'tin',.024,b,a)
 return s
TURN={'J6':(-90,)}   # 图形按此角度绘制，实际角度不同时整体旋转
def surface(k):
 if k in TURN:
    t=(TURN[k][0]-int(P[k]['kicad_angle_deg']))%360;q_=dict(P[k])
    if t%180:
        for a_,b_ in (('width','depth'),('envelope_w','envelope_d')):q_[a_],q_[b_]=q_[b_],q_[a_]
    s=surface0(k,q_);return at(0,0,s,f' rotate({t})') if t else s
 return surface0(k,P[k])
def surface0(k,r):
 pkg=bom[k]['package'];w,h,p,q=[float(r[j]) for j in ['width','depth','envelope_w','envelope_d']]
 if k.startswith('T'):
    return model(dot(0,0,w/2,'gold')+dot(0,0,w*.38,'#e9bf5e'))+(label(SILK[k],-1.02,.60,'#eef7ea') if k in SILK else '')+label(k[2:] if k.startswith('TD') else str(num(k)-1) if num(k)<9 else 'T',0,.57,'#5f4617')
 if k=='JF':
    return ''.join(rect(.35,2.6,'gold',.05,-4.03+.62*i) for i in range(14))+label('OLED',-1.75,.86,'#eef7ea')+label('1',.25,.75,'#eef7ea',-4.72)+label('14',.25,.75,'#eef7ea',4.95)
 if k=='U1':
    return outline(w,h,2,.15)+label('U1',-5.3,1.1,'#afc1cc',-5.2)+label('LATTICE',-2.7,1.05,'#afc1cc')+label('ECP5',-.2,2.9)+label('LFE5U-25F',2.2,1.2,'#d8e4ea')+label('7BG256I',4.9,1.02,'#afc1cc')
 if k=='SW5':   # 局部原点为占位中心，转轴在其下 3.0；上方为板外一侧
    arc=lambda R,a:(R*math.sin(math.radians(a)),3-R*math.cos(math.radians(a)))
    x,y=arc(6.6,82);u,v=arc(5.2,82);ring=f'<path d="M{n(-x)} {n(y)}A6.6 6.6 0 0 1 {n(x)} {n(y)}L{n(u)} {n(v)}A5.2 5.2 0 0 0 {n(-u)} {n(v)}Z" fill="#243247" stroke="#5a6b80" stroke-width=".1"/>'
    s=''.join(rect(1,1.3,'gold',.04,t,3.95) for t in (-3,-1,1,3))+''.join(rect(.85,3,'tin',.05,t*4.675,2.5) for t in (-1,1))
    s+='<path d="M-4.6 4.1V.6A5 5 0 0 1 4.6 .6V4.1Z" fill="#c9d1d4" stroke="#748087" stroke-width=".12"/>'+marks('M-1.5 1v1.9a1.5 1.5 0 0 0 3 0V1','#748087',.16)
    s+=rect(2.2,1.5,'#243247',.2,0,-3.8)+ring+''.join(f'<path d="M{n(arc(6.6,a)[0])} {n(arc(6.6,a)[1])}L{n(arc(6,a)[0])} {n(arc(6,a)[1])}" stroke="#7f91a8" stroke-width=".14"/>' for a in range(-78,79,6) if abs(a)>11)
    return s+label('SW5',.1,.95,'#37454b')
 if k in ('U2','J1','J2','J3','X1'):
    return art.body(r)
 if k in ('U3','U4'):
    # Mirrored pin marker relative to the actually projected pad 1.
    x,y=pad(POS,k,{'U3':'A2','U4':'1'}[k])
    corner=1+(x<float(r['cx'])) if y>float(r['cy']) else 4-(x<float(r['cx']))
    a=leads(w,h,p,q,7)+outline(w,h,corner,.11)
    return a+label(k,-h*.34,.77,'#aabac5')+label({'U3':'SDRAM','U4':'QSPI'}[k],-.20,min(w/5.36,1.44))+label({'U3':'32 MB','U4':'16 MB'}[k],h*.21,min(w/8,1.03),'#aac0c9')
 if k=='J6':   # JST PH 卧式，插口朝左，局部原点为本体中心
    return (''.join(rect(3.4,1.5,'tin',.1,-2.3,t*3.35)+rect(3.5,1,'tin',.05,3.45,t) for t in (-1,1))
     +rect(7.6,7.9,'ivory',.18)+rect(5.6,6.1,'#d9d4bf',.12,-.95)+rect(5.1,5.2,'#6d6a5c',.1,-1.25)
     +''.join(rect(3.6,.5,'gold',.05,-1.3,t) for t in (-1,1))+at(2.75,0,label('BAT',0,1.3,'#37454b')," rotate(-90)"))
 if k=='SW1':
    s=rect(11.74,5.4,'#101d2b',.2)+rect(11.56,5.2,'#215280',.14)
    for i in range(8):
        x=(i-3.5)*1.27
        for side in [-1,1]:s+=rect(.76,1.27,'tin',.03,x,side*3.81)
        s+=rect(.94,2.38,'#0e202e',.08,x,-.32)+rect(.81,1.04,'ivory',.08,x,.25)+label(str(i+1),1.48,.8,'#f4f7f9',x)
    return s
 if k in ['SW6','SW7','SW8']:
    return (model(rect(p,1.6,'tin',.12)+use('button')) if p>q else at(0,0,model(rect(q,1.6,'tin',.12)+use('button')),' rotate(90)'))+label({'SW6':'P','SW7':'B','SW8':'R'}[k],-.02,.79,'#edf7ed')
 if k[0]=='D' and num(k)<20:
    c={'D4':'#ffb02b','D5':'#8acc7a','D6':'#4bbbea'}.get(k,'#fffdee')
    return model((pads(w,h,p,q) if p>q else at(0,0,pads(h,w,q,p),' rotate(90)'))+rect(w,h,'ivory')+rect(w*.73,h*.76,c,.06))
 if k=='U1030':
    corner=1
    s=''.join(at(0,0,''.join(rect(1.475,.3,'tin',.03,-7.6625,6-.5*i)+rect(1,.22,'#c9d1d4',.02,-7.45,6-.5*i) for i in range(25)),f' rotate({t})') for t in (0,90,180,270))
    return s+outline(w,h,corner,.14)+label('U1030',-3.4,1.1,'#aabac5')+label('LOGIC',-.2,2.3)+label('LCMXO2-1200HC',2.7,1.1,'#aac0c9')+label('TG100',4.5,.95,'#aac0c9')
 rot=int(r['kicad_angle_deg'])%180
 if rot:w,h,p,q=h,w,q,p
 if k[0] in 'RCFL' or pkg.startswith('SOD'):
    s=pads(w,h,p,q)
    if r['status']=='DNP':s+=dashed(-w/2,-h/2,w,h,'#f2bc65',.065)
    elif k[0]=='L':
        s+=rect(w,h,'rim',.22)+rect(w-.10,h-.11,'#414950',.21)+dot(0,0,min(w,h)*.41,'#535d66')+label(str(bom[k]['value']).split()[0],0,w*.24)
    else:
        color='cream' if k[0]=='C' else '#14232a' if k[0]=='R' else '#cbd8da' if k[0]=='F' else 'mold'
        s+=rect(w,h,'tin',.045)+rect(w*.67,h,color,.035)
        if k[0]=='D':s+=rect(.15,h*.9,'#cbcfca',.02,-w*.2)
    return at(0,0,model(s),' rotate(90)') if rot else model(s)
 lead=7
 if 'DYY' in pkg:lead=16 if '16' in pkg else 14
 elif 'SOT23' in pkg or 'SOT-23' in pkg or 'SC70' in pkg:
    lead=6 if '-6' in pkg else 5 if '-5' in pkg else 3
 if lead in (3,5,6) and h>w:
    w,h,p,q=h,w,q,p;rot=90-rot
 s=model(leads(w,h,p,q,lead)+outline(w,h,1 if w>1.1 else 0))
 if rot:s=at(0,0,s,' rotate(90)')
 w,h=float(r['width']),float(r['depth'])
 if k[0]=='U' and max(w,h)>1.6:
    sz=min(.76,(max(w,h)-.22)/(len(k)*.64),min(w,h)*.39)
    s+=at(0,0,label(k,0,sz,'#e2eced')," rotate(-90)" if h>w else '')
 return s
def pcb(s):
 body=board.board(s).replace('JK / FPGA　•　5V IN　•　CUSTOM ONLY','JK-FPGA   /   14     ·     5V IN    ·    CUSTOM ONLY')
 for k in ('J1','J2'):
    for t,x,y,w,h,role in obst:
        if not role.startswith(k+' plated'):continue
        u=x+w/2;v=45-(y+h/2)
        if s=='B':u=W-u
        body+=at(u,v,rect(w-.24,h-.24,'tin',.28)+rect(w-.52,h-.53,'#0b1f25',.2))
 for k,r in P.items():
    if r['side']!=s:continue
    x,y=facepos(k);l=float(r['x_min']);p,q=float(r['envelope_w']),float(r['envelope_d'])
    body+=f'<g id="r-{k}" data-ref="{k}" transform="translate({n(x)} {n(y)})"><title>{esc(k+" · "+r["role"]+" / "+r["mpn"])}</title>'
    body+=surface(k)
    body+='</g>'
 if s=='F':
    for i,k in enumerate(('CHG','PWR','DONE')):body+=text(k,RIGHT-4.1+4.1*i,H-42.78,.62,'#f3fbeb','middle',680)
 else:
    for t in (-1.9,1.9):body+=dot(W-POS['SW5'][1]+t,H-40,.55,'#0b1f25')   # SW5 定位孔

 return body
def header(width,height,view):
 return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="{view}" font-family="Helvetica Neue, Arial, PingFang SC, sans-serif"><defs>'+board.defs().replace('1c4a45','1e514d').replace('153c3a','103e3b')+art.defs()+''.join(f'<g id="{v}">{k}</g>' for k,v in defs.items())+'''<style>.mesh{display:none}text{font-variant-numeric:tabular-nums}</style></defs>'''
boards={s:pcb(s) for s in 'FB'}
if __name__=='__main__':
 cnt={s:sum(r['side']==s and r['kind']!='铜面' for r in P.values()) for s in 'FB'}
 a=header(3472,1360,'0 0 151 59.15')+rect(151,59.15,'#f7f9f7',0,75.5,29.575)
 for s,x in (('F',3.1),('B',78.3)):
    a+=text('正面' if s=='F' else '背面（左右镜像）',x,3.1,1.74,'#122f38','start',700)+text(f'{cnt[s]} 个封装位置',x+69.6,3.1,1.16,'#00786a','end',600)+at(x,6.5,boards[s])
 a+=text('JK FPGA  /  14  ·  69.6 × 45 mm  ·  专用底板 5 V 输入  ·  元件间距 ≥ 0.30 mm',3.1,56.1,1.18,'#122f38','start',620)+text('试排，未布线',147.9,56.1,1.12,'#566f75','end',520)
 (D/'pair.svg').write_text(a+'</svg>');print(cnt)
