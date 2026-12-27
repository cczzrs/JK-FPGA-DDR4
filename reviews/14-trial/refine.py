import sys
from pins14 import *
src,seed,secs,T0,out=sys.argv[1:6];O=B
N=refs(read(O/(src+'-r.csv') if (O/(src+'-r.csv')).exists() else O/(src+'.csv')))
F=json.load(open(O/(src+'.json')));J=json.load(open(D/'pins.json'));L=links(J['gpio'],J['ch']['fpga'])
X=lambda k,p:next((q['x'],q['y']) for q in F[k]['pads'] if q['n']==str(p))
# 关键件：大电流路径、时钟、串阻、去耦、反馈
for a,b,w in [('R1401','U1001',8),('R1402','U1002',8),('R2021','X1',3),('C2064','X1',4),('C1003','U101',3),('C1018','U102',3),('C1461','U1061',3),('C1467','U1063',4),('D1060',X('J2','A4'),2),('D1140','U111',5),('R1141','U111',4),('R1140','U111',4),('C1147','D1140',1.5),('R1147','C1147',1),
 ('C1140','U111',5),('C1150','U112',5),('C1160','U1000',5),('C1130','U109',5),('C1170','U113',5),('C1180','U114',5),('C1142','U111',4),('C1152','U112',4),('C1162','U1000',4),('C1132','U109',4),('C1172','U113',4),('C1182','U114',4),('R2010',X('U4',1),2.5),('C3046',X('JF',13),3),('C3047',X('JF',14),3),('R1402','U1002',5),('C1103','U108',3),('C1106','U108',3),('R2030','U1',4),('R2016','U1',3),('C1173','U113',3),('C1183','U114',3),('D1140','U111',3),('D3000','J1',3),('D3001','J2',3),('C3044',X('JF',5),2)]:L.append((a,b,w))
for k,ps in {'C1240':(50,),'C1241':(100,),'C1471':(80,93),'C1472':(55,73),'C1473':(26,46),'C1474':(5,11,23)}.items():
    L=[t for t in L if k not in t[:2]]
    for p in ps:L.append((k,X('U1030',p),3/len(ps)))
u=lambda v:round(v*1000);names=[k for k,r in N.items() if r['side']=='B'];ix={k:i for i,k in enumerate(names)};fx={k for k in names if k in fixed}
if 'hold' in sys.argv:fx|={'U3','U4'}
Zs=[(x,y,x+w,y+h,0) for s,x,y,w,h,k in obst if s=='B']+[(QUIET[0],QUIET[1],QUIET[0]+QUIET[2],QUIET[1]+QUIET[3],1)]
o=[str(len(Zs))]+[' '.join(map(str,(*map(u,t[:4]),t[4]))) for t in Zs]+[str(len(names))]
for k in names:
    r=N[k];cx,cy=float(r['cx']),float(r['cy']);o.append(' '.join(map(str,(k,u(float(r['envelope_w'])),u(float(r['envelope_d'])),int(k[0]=='U'),int(k in fx),u(cx),u(cy),len(F[k]['pads']),*[v for q in F[k]['pads'] for v in (u(q['x']-cx),u(q['y']-cy))]))))
spot={}
for k,f in F.items():
    for q in f['pads']:spot.setdefault((round(q['x'],1),round(q['y'],1)),[]).append(q['net'])
good=lambda n:bool(n) and n!='GND' and not n.startswith('unconn');M=[]
for a,b,w in L:
    if not(isinstance(a,str) and a in ix):a,b=b,a
    if not(isinstance(a,str) and a in ix) or (a in fx and (not isinstance(b,str) or b not in ix or b in fx)):continue
    A=F[a]['pads']
    if isinstance(b,str) and b in ix:
        q=[(i,j) for i,s in enumerate(A) for j,t in enumerate(F[b]['pads']) if s['net']==t['net'] and good(s['net'])] or [(-1,-1)];M.append((ix[a],ix[b],0,0,w,q));continue
    if isinstance(b,str):   # 正面器件：取共网焊盘中最近的一个作定点
        T=[t for t in F[b]['pads'] if good(t['net']) and any(t['net']==s['net'] for s in A)];n=None;x,y=F[b]['x'],F[b]['y']
        if T:t=min(T,key=lambda t:math.dist((float(N[a]['cx']),float(N[a]['cy'])),(t['x'],t['y'])));n,x,y=t['net'],t['x'],t['y']
    else:
        x,y=b[:2];n=next((n for i in(-.1,0,.1) for j in(-.1,0,.1) for n in spot.get((round(x+i,1),round(y+j,1)),[]) if good(n) and any(n==s['net'] for s in A)),None)
    M.append((ix[a],-1,u(x),u(y),w,[(i,0) for i,s in enumerate(A) if n and s['net']==n] or [(-1,0)]))
o.append(str(len(M)));o+=[' '.join(map(str,(a,b,x,y,w,len(q),*[v for t in q for v in t]))) for a,b,x,y,w,q in M]
r=subprocess.run([O/'rf',secs,seed,T0],input='\n'.join(o),text=True,capture_output=True);print(out,'返回',r.returncode,r.stderr.strip()[-300:],'连线',len(M),'按焊盘',sum(t[5][0][0]>=0 for t in M))
pos={k:(v['side'],float(v['cx']),float(v['cy']),int(v['kicad_angle_deg'])) for k,v in N.items()}
for t in r.stdout.splitlines():
    k,x,y,q=t.split();pos[k]=('B',int(x)/1000,int(y)/1000,(pos[k][3]+90*int(q))%360)
save(pos,f'../../build/14/u1try/{out}.csv')
