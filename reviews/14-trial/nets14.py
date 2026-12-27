"""元件之间的连接关系与权重。权重表示走线长度的重要程度，只用于摆放。"""
from setup14 import *
pins=read(S8/'switch-pins.csv')
SW={}
for r in pins:
    if r['ref'] in bom:SW.setdefault(r['ref'],{})[r['net']]=r['pad']
POOL=[0,1,2,3,4,5,*range(8,20),35,38,39,40,*range(50,58)];ADC=list(range(42,50))
U2PIN={int(r['gpio']):int(r['module_pin']) for r in read(S8/'u2.csv') if r['gpio']}
FP={r['signal']:r['ball'] for r in read(U1CSV)}
EDGE={r['signal']:r['pin'] for r in read(S8/'edge.csv') if r['signal'] not in ('GND','EDGE_5V')}
fx=lambda k,p:(k,*pad(fixed,k,p))
# FPGA 空闲球：原 ADC、拨码灯和预留脚。旧 A11（现 B7）紧邻 50 MHz 时钟，不用
FREE=[r['ball'] for r in read(U1CSV) if r['role'] in ('ADC','RESERVE') or r['signal'] in ('F_DIP_Q','F_DIP_LOAD_N','F_HMI_CLK','F_HMI_ARM','F_LED_SER')]
LED=[f'LED{i}' for i in range(1,9)];LEDPIN=dict(zip(LED,(30,32,42,44,46,58,60,62)))
# U1030 每个信号的另一端：(元件, 引脚或 None, 权重)。元件为 U2 且引脚为字符串时，指 S31 可换信号
CSIG={'base_id_n':('J7',15,.4),'edge_5v_ok':('U1020',None,.4),'dbg_vbus_ok':('U1021',None,.4),'j2_vbus_ok':('U1022',None,.4),'vsys_ok':('U117',None,.4),'pwr_key_n':('SW6',None,.4),'run_en':('U1040',None,.4),'start_ok':('U1040',None,.4),
 'pg_3v3':('U111',None,.4),'en_f3v3':('U111',None,.4),'pg_core':('U113',None,.4),'en_core':('U113',None,.4),'pg_esp':('U112',None,.4),'fpga_req':('U2','FPGA_REQ',.4),'host_req':('U2','HOST_REQ',.4),'j2_id_n':('U105',None,.4),'esp_en':('U2',3,.4),
 'edge_otg_id':('J7',25,.3),'edge_vbus':('J7',27,.3),'chg_n':('U1061',None,.4),'pwr_flt_n':('U1062',None,.4),'host_flt_n':('U108',None,.4),'v5_pg':('U109',None,.4),'dip2_n':('SW1',None,.4),
 **{f'jog_local[{i}]':('SW5',None,.3) for i in range(3)},**{f'jog_edge[{i}]':('J7',(50,52,54)[i],.3) for i in range(3)},**{f'jog_fpga[{i}]':('U1',FP['FPGA_HMI_JOG_'+'LRP'[i]],.4) for i in range(3)},**{f'jog_esp[{i}]':('U2','JOG_'+'LRP'[i],.4) for i in range(3)},
 'scl':('U2',10,.5),'sda':('U2',11,.5),'cfg_scl':('SW1',None,.4),'cfg_sda':('U2',11,.4),
 'host_en':('U108',None,.4),'j2_dis':('Q1100',None,.3),'dis_f3v3':('Q1140',None,.3),'dis_esp':('Q1150',None,.3),
 'otg_oe_n':('U130',None,.4),'screen_oe_n':('U133',None,.4),'dbg_oe_n':('U135',None,.4),'jtag_oe_n':('U136',None,.4),'pair_oe_n':('U141',None,.4),'j1_oe_n':('U149',None,.4),'base_sel':('U135',None,.4),
 'core_ok':('R1428',None,.4),'ext5v_wake':('U2','EXT5V_WAKE',.4),'oled_vdd':('C3045',None,.2),'oled_ldo_en':('U3060',None,.4),'oled_rst_n':('JF',9,.4),'int_n':('U2','PWR_INT',.4),'led1':('R4050',None,.4),'led2':('R4051',None,.4)}
assert len(CSIG)==59 and all(v[0] in lib or v[0]=='J7' for v in CSIG.values()),[v for v in CSIG.values() if v[0] not in lib]
sys.path.insert(0,str(D.parent/'07-editor'))
import wires as _w
BUS={'U3':[],'U4':[],'X1':[]}
for _r in _w.paths():
    if _r[0] in ('SDRAM','QSPI','CLOCK'):a_,b_=_r[4].split('.'),_r[5].split('.');BUS[b_[0]].append((BG[a_[1]],b_[1]))
def orient(pos):
    '''存储和时钟按实际焊盘距离选朝向。'''
    for k,v in BUS.items():
        if k in fixed:continue
        s,x,y,a=pos[k];cost=lambda t:sum(math.dist(pad(pos,'U1',p),pad({**pos,k:(s,x,y,t)},k,q)) for p,q in v)
        pos[k]=(s,x,y,min(range(0,360,90) if k=='U3' else (a%180,a%180+180),key=cost))
    return pos
def links(gpio=None,fb=None):
    """gpio：信号 → GPIO。未分配时 S31 端按模组中心计。"""
    L=[]
    def at(k,p=None):
        if k=='J7':x,y=XY['J7',str(p)];return (x,y,-1)
        if p is not None and k in fixed:x,y=pad(fixed,k,p);return (x,y,'FB'.index(fixed[k][0]) if k!='U2' and k!='U1' else -1)
        return k
    def l(a,b,w):L.append((a,b,w))
    def star(a,bs,w):
        for b in bs.split():l(a,b,w)
    def s31(sig):return at('U2',U2PIN[gpio[sig]]) if gpio and sig in gpio else 'U2'
    # 电源主干
    for p in (5,6,9,10):l('U1001',at('J7',p),1)
    star('R1401','U1001 U101',3);star('R1402','U1002 U101',3)
    for p in ('A4','A9'):l('U1002',at('J1',p),1.6)
    l('U101','U102',3.5);l('U101','U1061',2);l('U1061','R1403',1.5);l('U1062','R1403',3);l('U1062','U102',3)
    l('J6','F1000',3);l('F1000','Q1112',3);l('Q1112','Q1113',4);l('Q1113','R1403',2.5);star('Q1111','Q1113 Q1112',1);l('D1111','Q1111',1)
    for k in ('U109','U111','U112','U113','U114','U1000'):l('U102',k,1)
    for u,i in (('U109',1),('U111',2),('U112',3),('U1000',4),('U113',5),('U114',6)):l(u,f'L100{i}',9)
    star('U1',' U113 U114 U111',1.6);l('U2','U112',2.5);l('U109','U108',1.5);l('U108','U107',3)
    for p in ('A4','A9'):l('U107',at('J2',p),1.6)
    l('U109','U3060',.8);l('U3060',at('JF',5),3);l('U3060','C3044',2.5);l('U3060','C3060',4);l('U121','J3',1.5);l('U112','U121',.8)
    star('U1063','R1401 R1402 R1403',.9);l('U1063','U2',.6)
    for n,(k,p,w) in CSIG.items():
        if k=='U2' and isinstance(p,str):l('U1030',s31(p),w)
        elif k in fixed and k!='SW1' and p is None:l('U1030',k,w)
        else:l('U1030',at(k,p) if p else k,w)
    l('U1040','SW6',.5);l('U1040','U112',.4)
    l('U1020','U1001',.5);l('U1021','U1002',.5);l('U1022','J2',.7);l('D1020',at('J7',9),7);l('D1020','U1001',2);l('D1030',at('J1','A4'),9);l('D1030','U1002',2)
    l('TP1000','U1061',.4);l('TP1000','TP1001',2.5);l('U105','J2',2);l('D1096',at('J2','A5'),3);l('D1096',at('J2','B5'),3);l('R1441',at('J1','A5'),2.5);l('R1442',at('J1','B5'),2.5);l('D1090',at('J1','A5'),3);l('D1090',at('J1','B5'),3)
    for q,u in (('Q1140','U111'),('Q1150','U112'),('Q1250','D5'),('Q1110','U1061'),('Q1100','U107')):l(q,u,1)
    for r,q in (('R1144','Q1140'),('R1154','Q1150'),('R1107','Q1100')):l(r,q,1.2)
    # 存储和时钟跟随 FPGA 对应引脚一侧
    for k,w in (('U3',14),('U4',5),('X1',5)):
        c=[pad(fixed,'U1',a) for a,b in BUS[k]];l(k,(sum(x for x,y in c)/len(c),sum(y for x,y in c)/len(c),-1),w)
    for i,p in enumerate((7,8,1,2,5,3)):l(f'R{3020+i}',at('U2',15+i),2.4);l(f'R{3020+i}',at('J3',p),1)
    # 高速与选路
    for k,j,s in (('D3000','J1',(('A6','A7'))),('D3001','J2',(('A6','A7')))):
        for p in s:l(k,at(j,p),5)
    for n,(a,b) in {'USB_DP':(55,'A6'),'USB_DM':(54,'A7')}.items():l('U130',at('U2',a),3);l('U130',at('J2',b),2);l('U130',at('J7',EDGE[n]),.8)
    for a,b in ((14,'A6'),(13,'A7')):l('U149',at('U2',a),1.5);l('U149',at('J1',b),1.5)
    for u in ('U140','U141','U142'):
        for n in SW[u]:
            if n.startswith('FPGA_PAR'):l(u,at('U1',FP[n[5:]]),2.6)
            if n.startswith('ESP_PAR'):l(u,s31(n),2.6)
    for s in ('TCK','TMS','TDI','TDO'):l('U136',at('U1',FP['FPGA_'+s]),1);l('U136',s31('ESP_JTAG_'+s),1);l('U136',at('J7',EDGE['FPGA_'+s]),.4)
    for s in ('OLED_SCL','OLED_SDA'):l('U133',s31(s),.5);l('U133','JF',.9);l('U133',at('J7',EDGE[s]),.3)
    l('U105','U1022',.3)
    for p in (27,36,37,3):l('U135',at('U2',p),.6)
    for s in ('UART0_TX','UART0_RX','ESP_BOOT_N','ESP_EN'):l('U135',at('J7',EDGE[s]),.25)
    star('U135','SW7 SW8 TD13 TD14',.3)
    for i,e in enumerate((16,18,22,24,26)):l(f'R{1451+i}',at('J7',e),.7);l(f'R{1451+i}',s31(f'EXT{i}'),.7)
    # 模拟输入：触点/焊盘 → 静电保护 → 分压 → 钳位 → 限流 → S31
    for i in range(2):
        l(f'D200{i}',at('J7',EDGE[f'AIN{i}']),3);l(f'D200{i}',f'TP{1+i}',.4);l(f'R210{i}',f'D200{i}',1.5);l(f'R210{i}',f'R211{i}',2.5);l(f'D201{i}',f'R211{i}',2.5);l(f'R213{i}',f'D201{i}',2);l(f'C211{i}',f'R213{i}',3);l(f'C211{i}',s31(f'AIN{i}') if gpio else at('U2',28+i),3)
    # 白灯、拨码、S31 直接控制
    for i in range(8):
        l(f'R405{i}',f'D{10+i}',1.6)
        if i in (2,3):l(f'R405{i}',s31(LED[i]),.4)
        elif i>3:l(f'R405{i}',at('U1',fb[LED[i]]) if fb else 'U1',.4)
    l('D6','R2002',.4);l('R1443','SW1',.6);l('R3004','SW1',.4);l('U109',s31('V5_REQ'),.2);l('Q1110',s31('CHG_STOP'),.2);l('R2020',s31('CLK_STOP'),.2)
    for k,(u,p,w) in {'C3000':('U2',2,3),'C3001':('U2',2,3),'C3002':('U2',3,3.5),'R3000':('U2',3,.6),'R4233':('U2',3,.6),'R3002':('U2',27,.5),'R3001':('U2',26,.5),'R3003':('U2',22,.5),'R3005':('U2',36,.5),'R3006':('U2',37,1),'R3007':('U2',36,1),'R3010':('U2',13,2.5),'R3011':('U2',14,2.5),'R3012':('U2',54,2.5),'R3013':('U2',55,2.5),'C3020':('J3',4,3),'C3021':('J3',4,3)}.items():
        x,y=pad(fixed,u,p);l(k,(x,y,1 if u=='J3' else -1),w)
    for i in range(4):l(f'C{1105+i}','U107',4)
    for i in range(2050,2061):l(f'C{i}','U1',2.6)
    # 其余阻容按用途里写明的对象就近放置
    have=collections.Counter(x for a,b,w in L for x in (a,b) if isinstance(x,str))
    for k,r in bom.items():
        if k not in lib or k in fixed or have[k]:continue
        ro=r['role'];t=k[0];w=.35
        if t=='C':w=3 if re.search('旁路|去耦|VDD|输入$|输出$|VBIAS|VAUX|NR/SS',ro) else 1.6
        elif re.search('反馈|IREF|FB[12]|SENSE|ILM|ISET|OVLO|OV[12]|CP2|PR1|分压|VBUS_DET|SNS|ILIM',ro):w=1.4
        elif re.search('串阻|限流|串联|隔离',ro):w=.8
        n=0
        for ref,_,p in re.findall(r'\b((?:U|Q|X|JF|J|D|L|SW)\d*)(\.([A-Z]?\d+))?',ro):
            if ref in lib and ref!=k:
                try:tgt=at(ref,p) if p and (BASE.get(ref,ref),p) in XY and ref in fixed else ref
                except KeyError:tgt=ref
                l(k,tgt,w if n==0 else w*.4);n+=1
            if n>1:break
        if not n:
            hint=[('^EN 复位','U2'),('TF_3V3|J3','J3'),('ESP_3V3 模组|ESP_EN|GPIO','U2'),('FPGA_3V3','U111'),('FPGA_1V1','U113'),('FPGA_2V5','U114'),('ESP_3V3','U112'),('PWR_KEY|START|RUN_EN|HOST_EN','U1030'),('VBUS_OK','U1022'),('VBUS 放电|放电管','Q1100'),('主机侧','U108'),('PWR_LED','Q1250'),('GND','U1'),('LOCAL_OLED','U133'),('J1 ','U149'),('J2 ','U130')]
            for a,b in hint:
                if re.search(a,ro):l(k,b,w);n=1;break
        if not n and t!='T':print('无连接',k,ro)
    for k,t in {'TD9':'U1','TD10':'U1','TD11':'U1','TD1':'U102','TD2':'U109','TD3':'U1000','TD4':'U112','TD5':'U111','TD6':'U114','TD7':'U113'}.items():l(k,t,.15)
    for k,p,w in (('C3045',8,6),('R3042',12,3),('D3040',10,4),('C3040',2,2),('C3041',3,2),('C3044',5,5)):l(k,at('JF',p),w)   # 屏幕座旁件按引脚就近
    # 有明确引脚时补：S31 模组入口电容
    return L
if __name__=='__main__':
    L=links();u=collections.Counter(x for a,b,w in L for x in (a,b) if isinstance(x,str))
    print(len(L),'孤立',[k for k in lib if not u[k] and k not in fixed]);assert all(x in lib for a,b,w in L for x in (a,b) if isinstance(x,str))
