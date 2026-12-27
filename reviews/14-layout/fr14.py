"""Freerouting 前后处理。
  fr14.py pre  a.dsn 输出.dsn 映射.json [L4 铺的电源网络]   改成本板规则；给了 L4 网络就连电源一起布；不给时 L4 铺地，电源网络只留第一个脚，不布
  fr14.py stat 映射.json 输入.dsn 结果.ses        统计布通情况"""
import re,sys,json,fnmatch,math,collections
PWR='FPGA_3V3 AON_3V3 ESP_3V3 VSYS FPGA_1V1 EDGE_5V J2_VBUS DBG_5V V5_BUF TF_3V3 5V_BUS FPGA_2V5'.split()
SE='*SDRAM_* *FLASH_* *CLK_50M* *_PAR_* *TF_CLK *TF_CMD *TF_D? *SD_CLK *SD_CMD *SD_D?'.split()
ispw=lambda n:n in PWR or 'HOST_5V' in n or 'VCCAUX' in n or re.fullmatch(r'BAT.*|.*_SEL|.*_LIM|BAT_F',n.split('/')[-1]) is not None and 'BASE_SEL' not in n
def parse(t):   # S 表达式 → 嵌套列表
    t=t.replace('(string_quote ")','(string_quote dq)');st=[[]]
    for m in re.finditer(r'"([^"]*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(':st.append([])
        elif m[2]==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(('"'+m[1]+'"') if m[1] is not None else m[3])
    return st[0][0]
u=lambda s:s.strip('"')
if sys.argv[1]=='pre':
    t=open(sys.argv[2],encoding='utf-8').read();pw=len(sys.argv)>5
    i=t.index('  (network');j=t.index('  (wiring');names=[u(x) for x in re.findall(r'\n    \(net ("[^"]*"|\S+)',t[i:j])];ids={n:f'N{k:03d}' for k,n in enumerate(names)};pins={}
    for m in re.finditer(r'\n    \(net ("[^"]*"|\S+)\s*\n\s*\(pins ([^)]*)\)',t[i:j]):pins[u(m[1])]=m[2].split()
    skip=[n for n in names if ispw(n)] if not pw else []
    cls=collections.defaultdict(list)
    for n in names:cls['usb' if fnmatch.fnmatchcase(n,'*USB*_D?') else 'hs' if any(fnmatch.fnmatchcase(n,p) for p in SE) else 'gnd' if n=='GND' else 'pwr' if ispw(n) else 'sig'].append(n)
    W=dict(usb=130,hs=135,gnd=200,pwr=250,sig=110);net='  (network\n'
    for n in names:
        if n in pins:net+=f'    (net {ids[n]}\n      (pins {" ".join(pins[n][:1] if n in skip else pins[n])})\n    )\n'
    for c,l in cls.items():net+=f'    (class {c} {" ".join(ids[n] for n in l)}\n      (circuit (use_via "Via[0-5]_450:200_um"))\n      (rule (width {W[c]}) (clearance 100))\n    )\n'
    net+='  )\n';h=t[:i];w=t[j:]
    h=re.sub(r'\(plane GND ',f'(plane {ids["GND"]} ',h);h=h.replace('(via "Via[0-5]_600:300_um" "Via[0-5]_450:200_um")','(via "Via[0-5]_450:200_um")').replace('(width 200)','(width 110)',1).replace('(clearance 200)','(clearance 100)',1)
    k=h.index('(layer In3.Cu');h=h[:k]+h[k:].replace('(type signal)','(type power)',1)
    L4=ids[sys.argv[5] if pw else 'GND'];m=re.search(r'\(plane \S+ (\(polygon) In4\.Cu([^)]*\)\))',h);h=h[:m.end()]+f'\n    (plane {L4} (polygon In3.Cu{m[2]}'+h[m.end():]   # L4 整层铺铜，不走信号
    # U1 球到其他铜 0.165、U107/U121 0.14：把焊盘加大，用 0.10 的统一间距
    h=h.replace('(circle F.Cu 320)','(circle F.Cu 450)').replace('(circle B.Cu 320)','(circle B.Cu 450)').replace('(circle F.Cu 265)','(circle F.Cu 345)').replace('(circle B.Cu 265)','(circle B.Cu 345)')
    a=h.index('(padstack "Via');h=h[:a]+h[a:].replace('(attach off)','(attach on)')   # 盘中孔免费塞孔盖平
    w=re.sub(r'\(net ("[^"]*"|[^\s)]+)\)',lambda m:f'(net {ids[u(m[1])]})',w).replace('(type route)','(type protect)')
    open(sys.argv[3],'w').write(h+net+w);need={n:len(p)-1 for n,p in pins.items() if n not in skip}
    json.dump(dict(ids=ids,skip=skip,cls=cls,pins=pins),open(sys.argv[4],'w'),ensure_ascii=False);print({c:len(l) for c,l in cls.items()},'不布的电源网络',len(skip),'要布的连接（按脚数减 1）',sum(need.values()),'其中 GND',need.get('GND'))
