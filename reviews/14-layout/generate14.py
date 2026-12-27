"""把第 14 版坐标、引脚和飞线装进第 07 版编辑器，输出可单独打开的 SVG 与 HTML。"""
from draw14 import *
from pins14 import PAR,JT,EXT,EXTPIN,SIDE_S,SIDE_D,SIDE_E,ONE,CSIG,CTRL,LED,LEDPIN
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET
import wires as w7
E7=D.parent/'07-editor';J=json.load(open(D/'pins.json'));G,CH=J['gpio'],J['ch'];ch=CH
r5=lambda v:int(float(v)) if float(v)==int(float(v)) else round(float(v),5)
ff=lambda v:('%.5f'%v).rstrip('0').rstrip('.') or '0'
def local(k,x,y):
    s,cx,cy,_=POS[k];return [r5((x-cx)*(1 if s=='F' else -1)),r5(cy-y)]
def lrect(k,l,d,r,u):
    a,b=local(k,l,u),local(k,r,d);return [min(a[0],b[0]),a[1],max(a[0],b[0]),b[1]]
COURT={'SW1':(28.68,24.0,40.92,33.2),'J6':(-.1,35.4,8.9,45.1),'J1':(J1X-5.32,36.3,J1X+5.32,45),'J2':(J2X-5.32,36.3,J2X+5.32,45),'J3':(47.43,27.345,63.13,45)}
COURT={k:(l+.1,d+.1,r-.1,u-.1) for k,(l,d,r,u) in COURT.items()}   # 接口安装框自带余量，扣除小件外扩的 0.10 mm
data={};holes={};body={}
for k,p in P.items():
    e=[float(p[t]) for t in ('x_min','y_min','x_max','y_max')];c=COURT.get(k) or ([e[0]-.3,e[1],e[2]+.3,e[3]] if k in('SW6','SW7','SW8') else e if k in ('SW5','JF','X1','U1','U2') or (k in fixed) else [e[0]-.1,e[1]-.1,e[2]+.1,e[3]+.1])
    data[k]=[p['side'],r5(p['cx']),r5(p['cy']),int(p['kicad_angle_deg']),r5(p['width']),r5(p['depth']),r5(p['z'] or 0),p['role'],p['mpn'] or '-',p['status'],lrect(k,*e),lrect(k,*c)]
    body[k]=surface(k)
for r in lands:
    k=r['ref']
    if k in ('J1','J2') and r['drill']:holes.setdefault(k,[]).append(local(k,float(r['x_mm'])+fixed[k][1]-float(old[k]['cx']),float(r['y_mm']))+[r5(r['width']),r5(r['depth'])])
holes['SW5']=[local('SW5',SWX+t,40.0)+[1.1,1.1] for t in (-1.9,1.9)]   # 定位孔
# ---- 飞线 ----
rows=[];seen=set()
def add(g,n,mode,grade,*seg):
    assert (g,mode,n) not in seen,(g,n);seen.add((g,mode,n));rows.append([g,n,mode,grade,seg[0][0],seg[-1][1],[list(s) for s in seg]])
c=lambda k:k+'.中心'
u2=lambda s:f'U2.{U2PIN[G[s]]}'
def ball(v):return tuple(ball(x) for x in v) if isinstance(v,(tuple,list)) else re.sub(r'^U1\.([A-Y]\d+)$',lambda m:'U1.'+BG[m[1]],v) if isinstance(v,str) else v   # 旧球名换成 BG256
for r in map(ball,w7.paths()):
    if r[0]=='TF':
        i=int(r[4].split('.')[1])-15;add('TF',r[1],'*','',(r[4],c(f'R{3020+i}')),(c(f'R{3020+i}'),r[5]))
    if r[0] in ('SDRAM','QSPI','CLOCK','EDGE') or (r[0]=='USB' and not r[1].startswith('DBG')):add(r[0],r[1],r[2],r[3],*r[6])
def sw(s):u,i=ch[s];return f'{u}.{SIDE_S[i]}',f'{u}.{SIDE_D[i]}',f'{u}.{SIDE_E[i]}'
for s in PAR:a,d,_=sw(s);add('PARLIO',s,'*','',(u2(s),d),(a,'U1.'+FP[s]))
for s in JT:
    a,d,e=sw('ESP_JTAG_'+s);b='U1.'+FP['FPGA_'+s]
    add('JTAG','FPGA_'+s,'L','',(b,d),(a,u2('ESP_JTAG_'+s)));add('JTAG','FPGA_'+s,'B','',(b,d),(e,'J7.'+EDGE['FPGA_'+s]))
for s,p in zip(EXT,EXTPIN):q_=c(ch[s][0]);add('EXT',s,'B','',(u2(s),q_),(q_,f'J7.{p}'))
for n,p,j,pn in (('USB_DP_FS','A6',14,(3,1)),('USB_DM_FS','A7',13,(5,7))):add('USB','DBG_'+n,'L','',(f'U2.{j}',f'U149.{pn[0]}'),(f'U149.{pn[1]}','J1.'+p))
for i in range(2):add('AIN',f'AIN{i}','*','',('J7.'+EDGE[f'AIN{i}'],c(f'TP{1+i}')),(c(f'TP{1+i}'),c(f'R210{i}')),(c(f'R210{i}'),c(f'R213{i}')),(c(f'R213{i}'),c(f'C211{i}')),(c(f'C211{i}'),u2(f'AIN{i}')))
for i in range(8):
    n=LED[i];src=f'U1030.{ch["ball"]["led%d"%(i+1)]}' if i<2 else u2(n) if i<4 else 'U1.'+ch['fpga'][n]
    add('LED',n,'L','',(src,c(f'R405{i}')),(c(f'R405{i}'),c(f'D{10+i}')));add('LED',n,'B','',(src,f'J7.{LEDPIN[n]}'))
for n,b in ch['fpga'].items():
    if n[0]=='D':add('LED',n,'*','',('U1.'+b,c('SW1')))
for n in ('DIP3','DIP4'):add('LED',n,'*','',(u2(n),c('SW1')))
for n,a,b,l_,j in (('OLED_SCL',2,1,16,10),('OLED_SDA',5,4,3,11)):
    add('OLED',n,'L','P',(u2(n),f'U133.{a}'),(f'U133.{l_}',f'JF.{j}'));add('OLED',n,'B','',(u2(n),f'U133.{a}'),(f'U133.{b}','J7.'+EDGE[n]))
for n,pin,d,e in (('UART0_TX',37,2,1),('UART0_RX',36,5,4),('ESP_BOOT_N',27,7,8),('ESP_EN',3,10,11)):add('UART',n,'B','',(f'U2.{pin}',f'U135.{d}'),(f'U135.{e}','J7.'+EDGE[n]))
for n,pin,d,l_,t in (('ESP_BOOT_N',27,7,9,'SW7'),('ESP_EN',3,10,12,'SW8'),('UART0_TX',37,2,16,'TD13'),('UART0_RX',36,5,3,'TD14')):add('UART',n,'L','',(f'U2.{pin}',f'U135.{d}'),(f'U135.{l_}',c(t)))
for n,k in (('V5_REQ','U109'),('CLK_STOP','X1.1'),('CHG_STOP','Q1110')):add('SLOW',n,'*','',(u2(n),k if '.' in k else c(k)))
for n,(k,p,w_) in CSIG.items():
    e_=c(k) if p is None else f'{k}.{p}' if not (k=='U2' and isinstance(p,str)) else u2(p)
    add('SLOW','U1030_'+n.upper(),'*','',(f'U1030.{ch["ball"][n]}',e_))
add('PMBUS','PWR_SCL','*','',('U2.10',c('U1063')),(c('U1063'),'U1030.'+ch['ball']['scl']));add('PMBUS','PWR_SDA','*','',('U2.11',c('U1063')),(c('U1063'),'U1030.'+ch['ball']['sda']))
add('PMBUS','CFG_SCL','*','',('U2.10',c('SW1')),(c('SW1'),'U1030.'+ch['ball']['cfg_scl']))
for n,m,*seg in (('EDGE_5V','B',('J7.9',c('U1001')),(c('U1001'),c('R1401')),(c('R1401'),c('U101'))),('DBG_5V','*',('J1.A4',c('U1002')),(c('U1002'),c('R1402')),(c('R1402'),c('U101'))),('5V_BUS','*',(c('U101'),c('U102'))),('CHARGE','*',(c('U101'),c('U1061')),(c('U1061'),c('R1403')),(c('R1403'),c('Q1113'))),
    ('BAT','*',(c('J6'),c('F1000')),(c('F1000'),c('Q1112')),(c('Q1112'),c('Q1113')),(c('Q1113'),c('R1403')),(c('R1403'),c('U1062')),(c('U1062'),c('U102'))),('FPGA_3V3','*',(c('U102'),c('U111')),(c('U111'),c('L1002')),(c('L1002'),c('U1'))),('FPGA_1V1','*',(c('U102'),c('U113')),(c('U113'),c('L1005')),(c('L1005'),c('U1'))),('FPGA_2V5','*',(c('U102'),c('U114')),(c('U114'),c('L1006')),(c('L1006'),c('U1'))),
    ('ESP_3V3','*',(c('U102'),c('U112')),(c('U112'),c('L1003')),(c('L1003'),'U2.2')),('AON_3V3','*',(c('U102'),c('U1000')),(c('U1000'),c('L1004'))),('V5_BUF','*',(c('U102'),c('U109')),(c('U109'),c('L1001')),(c('L1001'),c('U3060'))),('OTG_5V','L',(c('L1001'),c('U108')),(c('U108'),c('U107')),(c('U107'),'J2.A4')),('OLED_PWR','L',(c('U3060'),c('C3044')),(c('C3044'),c('JF'))),('TF_3V3','*',(c('U112'),c('U121')),(c('U121'),'J3.4'))):add('POWER',n,m,'',*seg)
term={}
for r in rows:
    for s in r[6]:
        for z in s:
            if z in term:continue
            k,p=z.split('.')
            if k=='J7':q=next(x for x in lands if x['ref']=='J7' and x['pin']==p);term[z]=['J7',r5(q['x_mm']),r5(q['y_mm']),q['face']]
            else:term[z]=[k]+(local(k,*pad(POS,k,p)) if p!='中心' else [0,0])
# ---- 改写第 07 版界面代码 ----
def patch(name,*reps):
    t=(E7/name).read_text()
    for a,b in reps:
        assert a in t,(name,a[:50]);t=t.replace(a,b)
    return t
GR="""const groups={
 POWER:['电源主干','#ff8f70'],PARLIO:['PARLIO','#57ffd5'],SDRAM:['SDRAM','#80cfff'],QSPI:['QSPI Flash','#ffc35d'],CLOCK:['50 MHz 时钟','#ff97cf'],
 AIN:['AIN 模拟输入','#ffc66f'],TF:['TF · SDIO','#baff94'],USB:['USB 数据 / CC','#4ee5ff'],LED:['灯与拨码','#ffd988'],UART:['UART / 启动','#fd9b72'],
 JTAG:['JTAG','#fc90be'],OLED:['OLED · I²C','#86ffbc'],PMBUS:['电源 I²C','#ffe27a'],SLOW:['控制线','#e6beff'],EXT:['S31 扩展 GPIO','#fff492'],EDGE:['FPGA 金手指','#88dbff']
}
const sets={CORE:['FPGA 专用',['PARLIO','SDRAM','QSPI','CLOCK']],IO:['S31 接口',['PARLIO','AIN','TF','USB','UART','JTAG','OLED','PMBUS','SLOW','EXT']],"""
t=(E7/'routes.js').read_text();a=t.index('const groups={');b=t.index("PERIPH:['全部专用'")
routes=t[:a]+GR+t[b:]
zones=patch('zones.js',("{id:'afe',name:'模拟前端预留',s:'F',x:58.275,y:19.135,w:14.25,h:6.27,c:'#f6bc66'}","{id:'afe',name:'模拟输入区',s:'B',x:62.2,y:9.8,w:6.4,h:4.4,c:'#f6bc66',avoid:false}"),(" {id:'wheel',name:'拨轮背部',s:'B',x:7.25,y:40.9625,w:12.2,h:8.075,c:'#8dc9ff',track:true},\n",''),(".map(v=>({...v,avoid:true,",".map(v=>({avoid:true,...v,"),("为 AIN0～7 的保护、滤波或缓冲预留。尚未选定电路，可以调整或删除。","AIN0、AIN1 的保护、分压、钳位和滤波。"))
# 屏幕 C18723006：面板 9.96×8.85，排线长 11，尾宽 9，颈宽 5.38
OLED=(('glassW=14.5,glassH=11.6,flexLength=12','glassW=9.96,glassH=8.85,flexLength=11'),('bendR=1,flatRun=5.8','bendR=.6,flatRun=8.2'),('t>=5.8','t>=6.6'),
 ('[-4.21,edge,3.79,rootY]:[-3.79,rootY,4.21,rootY+6]','[-2.69,edge,2.69,rootY]:[-2.69,rootY,2.69,rootY+2.8]'),('[-3.75,folded?edge:rootY+6,3.75,end]','[-4.5,folded?bend:rootY+2.8,4.5,end]'),
 ("'M-4.21 '+rootY+'V'+edge+'H3.79V'+rootY+'ZM-3.75 '+bend+'H3.75V'+end+'H-3.75Z':'M-3.79 '+rootY+'H4.21v4l-.46 2V'+end+'H-3.75v-6l-.04-2Z'","'M-2.69 '+rootY+'V'+edge+'H2.69V'+rootY+'ZM-2.69 '+bend+'H2.69L4.5 '+(end-6.3)+'V'+end+'H-4.5V'+(end-6.3)+'Z':'M-2.69 '+rootY+'H2.69V'+(end-8.2)+'L4.5 '+(end-6.3)+'V'+end+'H-4.5V'+(end-6.3)+'L-2.69 '+(end-8.2)+'Z'"),
 ('cy:end-5,','cy:end-6,'),(" line('M-3.75 '+(end-3.5)+'h7.5','#946c2d',.083,'.36 .18')\n",''),(' // Copper is hidden under the connector after engagement.\n const exposed=2.5-insert\n if(exposed>0)for',' for'),("rect(-3.4+i*.5,end-2.5,.3,exposed","rect(-4.19+i*.62,end-1.85,.32,1.85"),(" line('M-3.75 -1.9H3.75','#ffdc9e',.16)\n",''),
 ('rect(-4.21,edge,8,bendR','rect(-2.69,edge,5.38,bendR'),("'M-4.21 '+bend+'h8'","'M-2.69 '+bend+'h5.38'"),
 ("rect(-7.25,top,14.5,11.6,{rx:.1,fill","rect(-4.98,top,9.96,8.85,{rx:.1,fill"),('DS1 · ER-OLED0.49A1-1 · 14.50 × 11.60 mm','DS1 · X032-6032TSWAG02-H14 · 9.96 × 8.85 mm'),("rect(-7.25,top,14.5,11.6,{rx:.1,stroke:'#004b54'","rect(-4.98,top,9.96,8.85,{rx:.1,stroke:'#004b54'"),("rect(-7.25,top,14.5,11.6,{rx:.1,stroke:'#93fff3'","rect(-4.98,top,9.96,8.85,{rx:.1,stroke:'#93fff3'"),
 ('rect(-6.29,top+.81,12.58,6.98','rect(-4.03,top+.7,8.06,4.82'),('rect(-5.59,top+1.51,11.18,5.58','rect(-3.53,top+1.2,7.06,3.82'),
 ('translate(-4.85 -5.8) rotate(-90)','translate(0 -1.25)'),('rect(-5.43,-.86,10.86,1.72','rect(-4.6,-.8,9.2,1.6'),("'OLED · 14.5 × 11.6',0,.35,1.01","'OLED · 9.96 × 8.85',0,.32,.9"),
 ("title('OLED',0,top+4.05,1.74","title('OLED',0,top+3,1.4"),("'0.49″  /  64 × 32',0,top+5.87,.97","'0.32″  /  60 × 32',0,top+4.5,.8"),('rect(-6.54,top+8.46,13.08,2.25','rect(-4.5,top+6.4,9,1.8'),("'14.5 × 11.6 mm',0,top+10,.99","'9.96 × 8.85 mm',0,top+7.6,.9"),('x of [-7.25,7.25]','x of [-4.98,4.98]'),
 ("rect(-halfDepth,-.5,3.8,1,'#27414b')","rect(-1.3,.2,2.6,.34,'#df9a39')"),('排线平铺 · 插入深度待实配','排线平铺 · 焊接位置待实配'),('插深试值','排线端位置'),('尾直段 ≥ 5.8','尾直段 ≥ 6.6'),('≤ 12 mm','≤ 11 mm'))
display=patch('display.js',('r:(ps.JF.r+270)%360',f'r:(ps.JF.r+{(180-POS["JF"][3])%360})%360'),*OLED,("if(k==='JF'||ps[k].s!==p.s)continue","if(k==='JF'||ps[k].s!==p.s||part[k].z<=.6)continue"))
js=patch('editor.js',('14 芯 FPC 座 · O 开关虚框 · 拖动底座或玻璃','14 脚排线焊盘 · O 开关虚框 · 拖动焊盘或玻璃'),('r=ds.bendR===undefined?1:ds.bendR,t=ds.flatRun===undefined?5.8:ds.flatRun','ok=validBend(ds.bendR,ds.flatRun),r=ok?ds.bendR:.6,t=ok?ds.flatRun:8.2'),('?.775:0','?1.65:0'),('07 版','14 版'),("format:'jk-fpga-07-xy/3'","format:'jk-fpga-14-xy/1'"),("!['jk-fpga-07-xy/3','jk-fpga-06-xy/2','jk-fpga-04-xy/1'].includes(obj.format)","obj.format!=='jk-fpga-14-xy/1'"),("obj.format==='jk-fpga-07-xy/3'?obj.display:{insert:DEFAULT_INSERT,checkDS:true}","obj.display"))
for n,v in (('zones',zones),('routes',routes),('display',display)):js=js.replace(f'/* {n} */',v)
html=patch('panel.xml',('07 版','14 版'),('0.49″ OLED','0.32″ OLED'),('14.50 × 11.60 mm\u3000·\u3000FPC 12 mm','9.96 × 8.85 mm\u3000·\u3000FPC 11 mm'),('保持底座不动','保持焊盘不动'),('>插深<','>端位<'),('min="5.8" max="11.6"','min="6.6" max="10.6"'),('从排线插入端末端到半圆起点的直段长度，包含插入部分','从排线末端到半圆起点的直段长度，包含焊接部分'),('id="count">158',f'id="count">{len(data)}'))
cnt=collections.Counter(body.values());reuse={s:f'b{i}' for i,(s,n_) in enumerate(cnt.items()) if n_>1 and s}
use9=lambda s:f'<use xlink:href="#{reuse[s]}"/>' if s in reuse else s
def item(k):
    x,y=facepos(k);l,t,r,b=data[k][10]
    return f'<g class="item" id="p-{k}" transform="translate({ff(x)} {ff(y)})"><g class="pads"/><g class="case">{use9(body[k])}</g><rect class="hit" x="{ff(l)}" y="{ff(t)}" width="{ff(r-l)}" height="{ff(b-t)}"/></g>'
def face(s):
    scr=(D/'ds1.xml').read_text().strip() if s=='F' else ''
    base=board.board(s).replace('JK / FPGA','JK-FPGA / 14')
    return f'<g id="frame-{s}" transform="translate({75.1 if s=="B" else 0} 0)"><g id="measure-{s}" class="guide"/><g id="base-{s}">{base}</g><g id="reserves-{s}" class="guide"/><g id="parts-{s}">'+''.join(item(k) for k in data if data[k][0]==s)+f'</g><g id="other-{s}" class="guide"/><g id="lines-{s}" class="guide"/><g id="marks-{s}" class="guide"/><g id="screen-{s}" pointer-events="none">{scr}</g><g id="regions-{s}"/></g>'
app=(E7/'layout.xml').read_text()
DEF=board.defs()+art.defs()+''.join(f'<g id="{v}">{k}</g>' for k,v in defs.items())+''.join(f'<g id="{v}">{k}</g>' for k,v in reuse.items())
for a,v in (('DEFS',DEF),('FRAMES',face('F')+face('B')),('DATA',escape(json.dumps([data,holes,rows,term],ensure_ascii=False,separators=(',',':')))),('PANEL',html),('CSS',(E7/'ui.css').read_text().strip()),('JS',js.strip())):app=app.replace(f'__{a}__',v)
tree=ET.fromstring(app);ids=[i.attrib['id'] for i in tree.iter() if 'id' in i.attrib];assert len(ids)==len(set(ids)),[k for k,n_ in collections.Counter(ids).items() if n_>1][:5]
assert not set(re.findall(r'(?:xlink:href="|url\()#([\w-]+)',app))-set(ids)
(D/'JK-FPGA-layout.svg').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'+app)
(D/'JK-FPGA-layout.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>JK FPGA · 14 器件布局</title><style>html,body{margin:0;width:100%;height:100%;overflow:hidden}</style><body>'+app+'</body></html>')
print(len(data),'件',len(rows),'条线路',collections.Counter(r[0] for r in rows),len(app)//1024,'KB')
