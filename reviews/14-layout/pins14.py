"""按焊盘直线距离给 S31 可换引脚做最小总成本分配，同时选开关通道。"""
from place14 import *
from ortools.graph.python import linear_sum_assignment
SIDE_S=(16,3,9,12);SIDE_D=(2,5,7,10);SIDE_E=(1,4,8,11)   # TMUX1574 四个通道的 A 侧、公共端、B 侧
FIX={**{n:20+i for i,n in enumerate(('TF_D0','TF_D1','TF_D2','TF_D3','TF_CLK','TF_CMD'))},'USB_DM_FS':33,'USB_DP_FS':34,'UART0_TX':58,'UART0_RX':59,'ESP_BOOT_N':61,'PWR_SCL':6,'PWR_SDA':7}
PAR=[f'PAR_D{i}' for i in range(8)]+['PAR_CLK','PAR_VALID']
JT=['TCK','TMS','TDI','TDO'];EXT=[f'EXT{i}' for i in range(5)];EXTPIN=(16,18,22,24,26)
ONE={'FPGA_REQ':'U1030','HOST_REQ':'U1030','EXT5V_WAKE':'U1030','PWR_INT':'U1030','JOG_L':'U1030','JOG_R':'U1030','JOG_P':'U1030','V5_REQ':'U109','CLK_STOP':'X1','CHG_STOP':'Q1110','DIP3':'SW1','DIP4':'SW1','LED3':'R4052','LED4':'R4053','OLED_SCL':'U133','OLED_SDA':'U133'}
CTRL=('FPGA_REQ','HOST_REQ','V5_REQ','CLK_STOP','CHG_STOP')   # 用空出的 ADC1 引脚
INV={v[1]:k for k,v in CSIG.items() if v[0]=='U2' and isinstance(v[1],str)}
CBALL=[b for b,(k,f) in CP.items() if not (set(f.split('/'))&{'TDI','TDO','TCK','TMS','JTAGENB','PROGRAMN','INITN','DONE','SDA','SCL','SN'})]
W={**{s:4 for s in PAR},**{'ESP_JTAG_'+s:1.6 for s in JT},**{s:1.6 for s in EXT},**{s:.6 for s in ONE},'OLED_SCL':.8,'OLED_SDA':.8}
def d(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def lsa(cost):
    n=len(cost);m=len(cost[0]);a=linear_sum_assignment.SimpleLinearSumAssignment()
    for i in range(max(n,m)):
        for j in range(m):a.add_arc_with_cost(i,j,round(1000*cost[i][j]) if i<n else 0)
    assert a.solve()==a.OPTIMAL;return [a.right_mate(i) for i in range(n)]
def far(pos,gpio,n):
    k,p,_=CSIG[n]
    if k=='U2':return pad(pos,'U2',U2PIN[gpio[p]] if isinstance(p,str) else p)
    return pad(pos,k,p) if p else pos[k][1:3]
def balls(pos,gpio):
    '''U1030 的信号按直线距离分到普通 I/O 脚。'''
    ns=[n for n in CSIG if n not in ('cfg_scl','cfg_sda')];a=lsa([[d(far(pos,gpio,n),pad(pos,'U1030',b)) for b in CBALL] for n in ns]);return {**{n:CBALL[j] for n,j in zip(ns,a)},'cfg_scl':'86','cfg_sda':'85'}
def assign(pos,tight=False):
    P=lambda k,p:pad(pos,k,p);s31=lambda g:P('U2',U2PIN[g]);cen=lambda k:pos[k][1:3];ball={}
    # 通道：PARLIO 12 选 10，JTAG 4 选 4，扩展 8 选 5
    pc=[(u,i) for u in ('U140','U141','U142') for i in range(4)];ec=None
    c=[[d(pos[f'C211{i}'][1:3],s31(k)) for k in ADC] for i in range(2)];ain={f'AIN{i}':ADC[j] for i,j in enumerate(lsa(c))};COLS=POOL+[k for k in ADC if k not in ain.values()]
    gpio=None;hist=[]
    for step in range(12):
        def cs(sig,far,near,g):return near+(d(far,s31(g)) if g is not None else 0)
        g=(gpio or {}).get
        ch={}
        near=[[d(P('U1',FP[s]),P(u,SIDE_S[i]))+(d(P(u,SIDE_D[i]),s31(g(s))) if g(s) is not None else d(P(u,SIDE_D[i]),(49,32))) for u,i in pc] for s in PAR]
        for s,j in zip(PAR,lsa(near)):ch[s]=pc[j]
        near=[[d(P('U1',FP['FPGA_'+s]),P('U136',SIDE_D[i]))+.4*d(P('U136',SIDE_E[i]),XY['J7',EDGE['FPGA_'+s]])+(d(P('U136',SIDE_S[i]),s31(g('ESP_JTAG_'+s))) if g('ESP_JTAG_'+s) is not None else 0) for i in range(4)] for s in JT]
        for s,j in zip(JT,lsa(near)):ch['ESP_JTAG_'+s]=('U136',j)
        for i,t in enumerate(EXT):ch[t]=(f'R{1451+i}',0)
        sig=[s for s in W];cost=[]
        for s in sig:
            if s in PAR:t=P(ch[s][0],SIDE_D[ch[s][1]])
            elif s.startswith('ESP_JTAG'):t=P('U136',SIDE_S[ch[s][1]])
            elif s in EXT:t=cen(ch[s][0])
            elif ONE[s]=='U1030' and ball:t=P('U1030',ball[INV[s]])
            else:t=cen(ONE[s])
            row=[]
            for k in COLS:
                c=W[s]*d(t,s31(k))
                if s in ('PWR_INT','EXT5V_WAKE') and k>5:c=1e5
                if (s in CTRL)!=(k in ADC):c=1e5
                if k==54 and s not in ('LED3','LED4','ESP_JTAG_TCK','ESP_JTAG_TMS','ESP_JTAG_TDI'):c=1e5
                if tight and s in PAR and not 8<=k<=19:c=1e5
                row.append(c)
            cost.append(row)
        gpio={**ain,**dict(zip(sig,(COLS[j] for j in lsa(cost))))};tot=sum(cost[i][COLS.index(gpio[s])] for i,s in enumerate(sig));hist.append(tot)
        ball=balls(pos,gpio)
        if len(hist)>2 and abs(hist[-1]-hist[-2])<1e-6:break
    for s in list(gpio):
        if s in PAR:gpio['ESP_'+s]=gpio[s]
    ch['ball']=balls(pos,gpio)
    f=lsa([[d(P('U1',b),cen(f'R405{i}') if i<8 else cen('SW1'))+.5*(d(P('U1',b),XY['J7',str(LEDPIN[LED[i]])]) if i<8 else 0)+(3 if b[0] in 'RTUV' and b[1:] in '123' else 0) for b in FREE] for i in range(4,12)])
    ch['fpga']={(LED+['DIP5','DIP6','DIP7','DIP8'])[4+i]:FREE[j] for i,j in enumerate(f)}
    return gpio,ch
def lengths(pos,gpio,ch):
    """逐信号各段直线距离，经开关时分两段。"""
    P=lambda k,p:pad(pos,k,p);s31=lambda g:P('U2',U2PIN[g]);R=[]
    for s in PAR:u,i=ch[s];R.append(('PARLIO',s,d(P('U1',FP[s]),P(u,SIDE_S[i])),d(P(u,SIDE_D[i]),s31(gpio[s])),f'{u} 通道{i+1}'))
    for s in JT:u,i=ch['ESP_JTAG_'+s];R.append(('FPGA JTAG','ESP_JTAG_'+s,d(P('U1',FP['FPGA_'+s]),P(u,SIDE_D[i])),d(P(u,SIDE_S[i]),s31(gpio['ESP_JTAG_'+s])),f'{u} 通道{i+1}'))
    for s,p in zip(EXT,EXTPIN):u=ch[s][0];R.append(('扩展 GPIO',s,d(XY['J7',str(p)],pos[u][1:3]),d(pos[u][1:3],s31(gpio[s])),f'J7.{p} · {u}'))
    for i in range(2):R.append(('模拟输入',f'AIN{i}',d(XY['J7',EDGE[f'AIN{i}']],pos[f'R210{i}'][1:3]),d(pos[f'C211{i}'][1:3],s31(gpio[f'AIN{i}'])),'分压、钳位、滤波'))
    for n,b in ch['fpga'].items():R.append(('FPGA 灯和拨码',n,0,d(P('U1',b),pos['R405'+str(int(n[-1])-1) if n[0]=='L' else 'SW1'][1:3]),'U1.'+b))
    for s,k in ONE.items():
        if k!='U1030':R.append(('慢速控制',s,0,d(pos[k][1:3],s31(gpio[s])),k))
    for n,b in ch['ball'].items():
        z=d(P('U1030',b),far(pos,gpio,n));s=n;R.append(('U1030 控制',s,0,z,f'U1030.{b}'))
    return R
def summary(pos,gpio,ch):
    G=collections.defaultdict(list)
    for g,s,a,b,n in lengths(pos,gpio,ch):G[g].append(a+b)
    return {g:(round(sum(v)/len(v),2),round(max(v),2)) for g,v in G.items()}
def stats(pos,L):
    """去耦和反馈元件到所属对象的中心距。"""
    out=collections.defaultdict(list)
    for a,b,w in L:
        if isinstance(a,str) and isinstance(b,str) and a in pos and b in pos and (a[0]=='C' and w>=3 or w==9):out['电感' if w==9 else '去耦'].append((math.hypot(pos[a][1]-pos[b][1],pos[a][2]-pos[b][2]),a,b))
    return {k:(round(sum(x[0] for x in v)/len(v),2),[(round(x[0],1),x[1],x[2]) for x in sorted(v)[-4:]]) for k,v in out.items()}
def report(pos,gpio,ch):return summary(pos,gpio,ch),stats(pos,links(gpio,ch.get('fpga')))
if __name__=='__main__':
    gap,room,seed=float(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]);big=[k for k in lib if not SMALL(k)]
    g=None;a=None
    for i in range(3):   # 大件与引脚交替优化
        a=solve(links(g,ch['fpga'] if g else None),2,gap*room,seed+i,start=a,only=big,cool=1,soft=8 if a is None else 4)
        if not a:sys.exit('大件未排下')
        full=dict(a)|{k:a['U1030'] for k in lib if k not in a}
        g,ch=assign(full)
    print('仅大件 PARLIO',summary(full,g,ch)['PARLIO'])
    pos=solve(links(g,ch['fpga']),6,gap,seed,start=a,cool=1,soft=26,T0=6)
    if not pos:sys.exit('未排下')
    pos=orient(pos);g,ch=assign(pos)
    n=f'try-{gap}-{room}-{seed}';save(pos,f'../../build/14/{n}.csv');json.dump([g,ch],open(B/(n+'.json'),'w'))
    print(gap,room,seed,*report(pos,g,ch),sep='\n ')
