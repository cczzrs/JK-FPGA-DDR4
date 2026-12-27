"""冻结坐标并生成 S31 引脚表、扩展口表、触点改动表。--from 指定候选坐标，缺省用现有 placement.csv。--keep 保留 S31 和 FPGA 引脚，只重分 U1030。"""
from pins14 import *
if '--from' in sys.argv:
    pos=load('../../build/14/'+sys.argv[sys.argv.index('--from')+1]);g,ch=assign(pos)
    pos=solve(links(g,ch['fpga']),12,.3,7,start=pos,cool=1);save(orient(pos))
pos=load();t,tc=assign(pos,True)
if '--keep' in sys.argv:J=json.load(open(D/'pins.json'));g,ch=J['gpio'],J['ch'];ch['ball']=balls(pos,g)   # 只重分 U1030 的脚
else:g,ch=assign(pos)
print('随布线',summary(pos,g,ch));print('PARLIO 限 GPIO8～19',summary(pos,t,tc)['PARLIO'])
note={'PWR_SCL':'电源 I²C，固定；接 U1063、U1030','PWR_SDA':'电源 I²C，固定；接 U1063、U1030','ESP_BOOT_N':'启动绑带，经 U135','UART0_TX':'经 U135','UART0_RX':'经 U135','USB_DM_FS':'调试 USB D−，经 U149','USB_DP_FS':'调试 USB D+，经 U149'}
USE={'PWR_INT':'入，低有效；状态变化或测量报警，可唤醒','EXT5V_WAKE':'入；外部 5 V 到来唤醒','FPGA_REQ':'出；默认高，开 FPGA 电源','HOST_REQ':'出；默认低，OTG 主机输出关','V5_REQ':'出；默认高，低则关 5 V 外设和 TF','CLK_STOP':'开漏；拉低停 50 MHz','CHG_STOP':'出；默认低，高则暂停充电','JOG_L':'入，低有效；拨轮左','JOG_R':'入，低有效；拨轮右','JOG_P':'入，低有效；拨轮按下','DIP3':'入；拨码第 3 位，选分区','DIP4':'入；拨码第 4 位，用户','LED3':'出；白灯 3，并到 J7.42','LED4':'出；白灯 4，并到 J7.44'}
L={s:(a,b,n) for G,s,a,b,n in lengths(pos,g,ch)};sig={**FIX,**{k:v for k,v in g.items() if not k.startswith('ESP_PAR')}}
back={v:k for k,v in sig.items()};assert len(back)==len(sig)==50,(len(back),len(sig))
for k in sorted((set(POOL)|set(ADC))-set(back)):back[k]='备用'
rows=[]
for r in read(S8/'u2.csv'):
    if not r['gpio']:continue
    k=int(r['gpio']);s=back.get(k)
    kind='绑带保护' if k in(36,37,60) else '固定' if k in FIX.values() else 'ADC1 组' if k in ADC else '随布线可换'
    a,b,n=L.get(s,('','',''));rows.append(dict(gpio=k,模组焊盘=r['module_pin'],信号=s or 'STRAP',类别=kind,经由=(n+('；'+USE[s] if s in USE else '')) or note.get(s,'直连 TF 卡座，经 R302x' if k in range(20,26) else '启动配置，保留'),S31段_mm=round(b,2) if b!='' else '',另一段_mm=round(a,2) if a else ''))
rows.sort(key=lambda r:r['gpio']);write(D/'s31-pins.csv',rows)
write(D/'status-regs.csv',[dict(地址=a,位=b,含义=c) for a,b,c in [(0,7,'5 V 外设正常'),(0,6,'OTG 输出故障'),(0,5,'输入或电池限流故障'),(0,4,'FPGA 供电正常'),(0,3,'充电中'),(0,2,'OTG 口 VBUS 有效'),(0,1,'OTG 作主机'),(0,0,'已插底板'),(1,7,'OLED 就绪'),(1,6,'S31 供电就绪'),(1,5,'拨码为自动开机'),(2,'7～0','逻辑版本 0x11')]])
BANK={r['ball']:r['bank'] for r in read(U1CSV)}
write(D/'fpga-new-pins.csv',[dict(信号=n,FPGA球=b,Bank=BANK[b],用途=(f'白灯 {n[3]}，高电平点亮，并到 J7.{LEDPIN[n]}' if n[0]=='L' else f'拨码第 {n[3]} 位，开内部上拉，0 为 ON')) for n,b in sorted(ch['fpga'].items())]+[dict(信号='拨轮'+'左右按'[i],FPGA球=FP['FPGA_HMI_JOG_'+'LRP'[i]],Bank=0,用途='来自 U1030，低有效') for i in range(3)])
E9=[{x:re.sub(r'\bU1\.([A-Y]\d+)\b',lambda z:'U1.'+BG[z[1]],v or '') for x,v in r.items()} for r in read(D.parent/'13-layout/edge.csv')];chg=[]
for r in E9:
    o=r['signal']
    n=[k for k,v in LEDPIN.items() if str(v)==r['pin']]
    if n:
        i=int(n[0][3]);e=f'U1030.{ch["ball"]["led%d"%i]}' if i<3 else f'U2.{U2PIN[g[n[0]]]}' if i<5 else f'U1.{ch["fpga"][n[0]]}'
        r.update(signal=n[0],endpoint=e,direction='OUT',voltage='3.3 V',path='直连，与板上白灯同脚',standalone='板上显示',carrier='同步显示，底板只接收；无电时不得吸电流')
    if r['pin'] in ('238','242','246','250','254','258'):r.update(signal='NC',group='NC',endpoint='',direction='',voltage='',path='不连接',standalone='留空',carrier='留空')
    if r['pin'] in ('230','234'):r.update(endpoint=f'U2.{U2PIN[g[r["signal"]]]}',path='静电保护 → 分压 → 钳位 → 滤波')
    if r['pin'] in ('25','27','50','52','54'):r['path']='U1030'
    if r['pin'] in ('41','45'):r['path']={'41':'U136.8','45':'U136.1'}[r['pin']]
    if r['pin']=='116':r.update(signal='CORE_OK',group='ID',endpoint='R1428 → U1030',direction='OUT',voltage='3.3 V',standalone='不使用',carrier='高：FPGA 供电有效；低：底板停止驱动',path='U1030 → R1428')
    for i,p in enumerate(EXTPIN):
        if r['pin']==str(p):r.update(signal=f'EXT{i}',endpoint=f'U2.{U2PIN[g[f"EXT{i}"]]}',path=ch[f'EXT{i}'][0])
    if o!=r['signal']:chg.append((r['pin'],o,r['signal']))
write(D/'edge.csv',E9)
IN={'base_id_n','edge_5v_ok','dbg_vbus_ok','j2_vbus_ok','vsys_ok','pwr_key_n','run_en','pg_3v3','pg_core','pg_esp','fpga_req','host_req','j2_id_n','esp_en','edge_otg_id','edge_vbus','chg_n','pwr_flt_n','host_flt_n','v5_pg','dip2_n','scl'}|{f'jog_{a}[{i}]' for a in ('local','edge') for i in range(3)}
IO={'sda','cfg_sda','cfg_scl'};DIR=lambda n:'双向' if n in IO else '入' if n in IN else '出'
DOWN={'host_req','run_en','edge_vbus'}
rows=[];lpf=[]
for n,b in sorted(ch['ball'].items()):
    k,p,_=CSIG[n];pull='DOWN' if n in DOWN else 'UP' if n in IN and n not in ('scl','esp_en') else 'NONE'
    rows.append(dict(信号=n,焊球=b,Bank=CP[b][0],方向=DIR(n),用途='烧录口' if n.startswith('cfg') else '数据口' if n in ('scl','sda') else '',内部上下拉=pull,另一端=k+('.'+str(U2PIN[g[p]] if isinstance(p,str) and k=='U2' else p) if p else ''),直线_mm=round(d(pad(pos,'U1030',b),far(pos,g,n)),2)))
    lpf+=[f'LOCATE COMP "{n}" SITE "{b}";',f'IOBUF PORT "{n}" IO_TYPE=LVCMOS33 PULLMODE={pull};']
write(D/'u1030-pins.csv',rows);(D/'cpld/ctrl.lpf').write_text('\n'.join(lpf)+'\n');json.dump(dict(gpio=g,ch=ch),open(D/'pins.json','w'),ensure_ascii=False)
print('触点改动',chg);print('GND',sum(r['signal']=='GND' for r in E9));print({k:v for k,v in sorted(back.items())})
print({s:ch[s] for s in PAR},ch['fpga'])
