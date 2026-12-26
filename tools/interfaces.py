"""Build the 260 contacts, independent of artwork, in a component-side frame."""
from pathlib import Path
import csv
import json
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / 'hardware'
G = json.loads((HW/'mechanical/geometry.json').read_text())


def records(path):
    with (ROOT/path).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def require(test, message):
    if not test:
        raise ValueError(message)


def write_csv(path, rows):
    with (ROOT/path).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def finger(n):
    i = (n - 1)//2
    x = G['contact_x1' if n % 2 else 'contact_x2'] + i*G['contact_pitch']
    if i >= G['contacts_before_key_per_side']:
        x += G['contact_gap_pitch'] - G['contact_pitch']
    return x, G['contact_lower_edge'] + G['contact_length']/2


def interfaces():
    fp = records('fpga/pins.csv')
    esp = records('firmware/esp32s31-pins.csv')
    require(len(fp) == len({p['ball'] for p in fp}) == 381, 'FPGA package')
    require(len(esp) == len({p['module_pin'] for p in esp}) == 64, 'module package')
    ev = {p['edge_signal']:p for p in esp if p['edge']=='switched'}
    fs = {p['signal']:p for p in fp if p['signal']}
    es = {p['signal']:p for p in esp if p['signal']}
    for s in ['PAR_CLK','PAR_VALID']+['PAR_D%d'%i for i in range(8)]:
        require(fs[s]['role']=='PARLIO' and es[s]['edge']=='none',s)
    require({s for s in es if s.startswith('PAR_')} ==
            {s for s in fs if s.startswith('PAR_')} and
            sum(s.startswith('PAR_') for s in es)==10,'PARLIO width')
    require(all(r['edge']=='none' for r in esp if r['signal'].startswith('TF_')), 'TF exclusivity')
    byball = {p['ball']:p for p in fp if p['role']=='EDGE'}
    pset = sorted([p for p in byball.values() if p['pair_ball'] and p['differential'].startswith('True_OF_')],
                  key=lambda p:(['7','6','0','1','2','3'].index(p['bank']),int(p['priority']),p['pio']))
    pairs = []
    for p in pset:
        q=byball[p['pair_ball']]
        require(q['pair_ball']==p['ball'] and q['bank']==p['bank'] and
                q['differential'].startswith('Comp_OF_'), 'pair '+p['ball'])
        pairs.append([p['signal'], q['signal']])
    single = [p['signal'] for p in byball.values() if not p['pair_ball']]
    require(len(pairs)==59 and len(single)==1, 're-evaluate connector budget')
    # Each physical pair occupies adjacent contacts on the same face.
    # Physical slot 58/59 is split by the key. Keep the ADC at the far end.
    def bundle(start,end):
        return sum([a+['GND'] for a in pairs[start:end]],[])
    def segment(length, signals):
        require(len(signals)<=length, 'segment overrun: '+str(len(signals)))
        return signals + ['GND']*(length-len(signals))
    supply='GND EDGE_5V EDGE_5V GND EDGE_5V EDGE_5V GND '.split()
    f0=supply+('BASE_ID_N GND USB_DM USB_DP GND OTG_ID VBUS_VALID GND '
               'UART0_TX UART0_RX ESP_BOOT_N ESP_EN GND '
               'FPGA_TCK FPGA_TMS FPGA_TDI FPGA_TDO GND').split()
    b0=supply+('I2S_MCLK I2S_BCLK GND I2S_LRCK I2S_DIN I2S_DOUT GND '
               'AUD_SCL AUD_SDA GND OLED_SCL OLED_SDA GND '
               'HMI_KEY_R HMI_KEY_G HMI_KEY_B GND HMI_JOG_L HMI_JOG_R HMI_JOG_P GND '
               'HMI_LED_R HMI_LED_G HMI_LED_B GND').split()
    front = segment(58, f0+bundle(0,11)) + segment(72,['GND']+bundle(19,42)+single)
    back = segment(58, b0+bundle(11,19)) + segment(56,['GND']+bundle(42,59))
    back += sum([['AIN%d'%i,'GND'] for i in range(8)], [])
    require(len(front)==len(back)==130,'contact count')
    signals = dict(enumerate([s for col in zip(front,back) for s in col],1))
    indices = {s:n for n,s in signals.items()}
    require(set(ev) == {s for s in signals.values() if s in ev} and len(ev)==26,'S31 switched')
    require(len(byball)==sum(fs[s]['role']=='EDGE' for s in signals.values() if s in fs),'FPGA count')
    require(all(n==1 or s in ('EDGE_5V','GND') for s,n in Counter(signals.values()).items()),'duplicate signal')
    pair = {p[0]:p[1] for p in pairs+[["USB_DP","USB_DM"]]}
    pair.update({v:k for k,v in pair.items()})
    rows=[]
    for n,s in signals.items():
        x,y=finger(n)
        st = '开关断开，接口稳定后先断后通'
        single_mode='金手指断开，接板载'
        base_mode='底板接管，板载隔离'
        voltage='3.3 V'
        alt=''
        bank=''
        note=''
        if s in ('EDGE_5V','GND'):
            grp='PWR' if s!='GND' else 'GND'
            direction='IN' if grp=='PWR' else 'REF'
            origin='输入保护' if grp=='PWR' else 'GND'
            voltage='5 V' if grp=='PWR' else '0 V'
            single_mode='无输入' if grp=='PWR' else '共地'
            base_mode='最高优先级，可充电' if grp=='PWR' else '共地'
            st='输入反向阻断' if grp=='PWR' else '共地'
            note='八触点并联，载流须核准' if grp=='PWR' else '回流地'
        elif s=='BASE_ID_N':
            grp='ID'
            origin='硬件识别逻辑 → U2.'+es['BASE_ID_SENSE']['module_pin']
            direction='IN'
            single_mode='悬空，板内弱上拉'
            base_mode='底板无源接地'
            st='禁止外加电压'
            note='本版提案，识别与底板电源有效分开检测'
        elif s.startswith('AIN'):
            i=int(s[3:])
            grp='ADC'
            origin='U5.%s / TP%d'%([26,27,28,1,2,3,4,5][i],i+1)
            voltage='0–3.3 V'
            direction='IN'
            single_mode=base_mode='与板载焊盘直连，前端共用'
            st='失电禁止驱动'
            note='单一信号源，焊盘可高阻探测'
        elif s in ev:
            p=ev[s]
            origin='U2.'+p['module_pin']
            alt=p['pad']
            if p['gpio']:
                gpio='GPIO'+p['gpio']
                alt=gpio if alt=='IO'+p['gpio'] else alt+' / '+gpio
            direction=p['direction'].upper()
            grp='S31_MUX'
            if s.startswith('HMI_'):
                t = fs[s.replace('HMI_LED_','FPGA_LED_')]
                origin+=' + U1.'+t['ball']
                bank=t['bank']
                grp='HMI'
                note='硬件 OR 合成后输出，底板加驱动' if 'LED' in s else '共享输入，底板按键对地'
            elif s.startswith('USB_'):
                voltage='USB 2.0 HS'
                note='差分对，禁止复用为 GPIO'
            elif s in ('VBUS_VALID','OTG_ID'):
                note='底板逻辑状态，禁止直连 CC 或 VBUS'
            elif s.startswith(('UART','ESP_')):
                note='串口与自动下载互锁，BOOT/EN 仅开漏拉低'
            elif s.startswith(('AUD','OLED')):
                note='开漏，底板上拉至自身受控 3.3 V'
            else:
                note='以 S31 为主机'
        else:
            p=fs[s]
            origin='U1.'+p['ball']
            direction=p['direction']
            alt=' '.join(t for t in [p['pio'],p['dual'],p['dqs']] if t)
            if p['role']=='JTAG':
                grp='JTAG'
                bank='VCCIO8'
                single_mode='金手指断开，S31 读取' if s=='FPGA_TDO' else '金手指断开，由 S31 驱动'
                note='底板独占，TDO 相对核心板为输出'
            else:
                require(p['role']=='EDGE' and p['volts']=='3.3',s)
                grp='FPGA'
                bank=p['bank']
                single_mode=base_mode='FPGA 直连'
                st='配置阶段和未供电时底板保持高阻'
                note='配对指物理资源，电气制式另核' if s in pair else '单端，核 VREF 复用'
        partner=indices[pair[s]] if s in pair else ''
        if partner:
            require(abs(n-partner)==2 and abs(abs(finger(partner)[0]-x)-0.5)<1e-5,'pair split')
        rows.append(dict(pin=n,side='F' if n%2 else 'B',slot=(n+1)//2,
                         x_mm=f'{x:.3f}',y_mm=f'{y:.3f}',signal=s,group=grp,
                         endpoint=origin,bank=bank,direction=direction,voltage=voltage,
                         pair_pin=partner,mux_info=alt,standalone=single_mode,carrier=base_mode,
                         reset_or_enable=st,note=note))
    require(Counter(r['group'] for r in rows)==dict(FPGA=119,S31_MUX=17,HMI=9,ADC=8,
            JTAG=4,ID=1,PWR=8,GND=94),'contact totals')
    return rows


def pinout_page(result):
    template=(ROOT/'tools/pinout.html').read_text()
    data=json.dumps(result,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    require(template.count('__PIN_DATA__')==1,'pinout template')
    return template.replace('__PIN_DATA__', data)


if __name__ == '__main__':
    result=interfaces()
    write_csv('hardware/edge.csv',result)
    (ROOT/'docs/pinout.html').write_text(pinout_page(result))
    print('260 contacts',Counter(r['group'] for r in result))
