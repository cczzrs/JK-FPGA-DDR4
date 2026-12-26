"""Generate an UNROUTED KiCad interface study. Never write into the user's edited PCB."""
import json
import sys
import uuid
from pathlib import Path
from interfaces import G, HW, records, require, interfaces, finger
from switches import circuits
from layout import W,H,placement,verify

PROJECT='JK-A0'
ROOTID='9d825fe7-dc65-5e2b-86fa-d8868084ffb4'
def uid(tag):
    return str(uuid.uuid5(uuid.UUID(ROOTID),tag))
def dec(n):
    return f'{n:.5f}'.rstrip('0').rstrip('.') or '0'
def pair(x,y):
    return f'{dec(x)} {dec(y)}'

def part_data(rows):
    # (pin number, symbol pin name, net, x, y, width, height, pad kind)
    fingers=[]
    for r in rows:
        n=r['pin']
        x,y=finger(n)
        net=r['signal']
        if r['group'] in ('HMI','JTAG','S31_MUX'):
            net='EDGE_'+net
        fingers.append((str(n),'F' if n%2 else 'B',net,x,-y,.35,2.55,'edge'))
    chips=[]
    for p in records('fpga/pins.csv'):
        ball=p['ball']
        col=int(ball[1:])-1
        row='ABCDEFGHJKLMNPRTUVWY'.index(ball[0])
        net=p['signal']
        if p['role']=='PARLIO' or net.startswith('HMI_'):
            net='FPGA_'+net
        chips.append((ball,p['pio'],net,(col-9.5)*.8,(row-9.5)*.8,.4,.4,'bga'))
    mod=[]
    for p in records('firmware/esp32s31-pins.csv'):
        n=int(p['module_pin'])
        net=p['signal']
        if net=='ANT2_NC': net=''
        if net.startswith(('PAR_','HMI_','TF_')): net='ESP_'+net
        if n==41:
            for x in [-1.4,0,1.4]:
                for y in [-1.4,0,1.4]:
                    mod.append(('41','EP',net,7.5+x-9,10.21+y-10.25,.9,.9,'smd'))
            continue
        if n<=14: x,y,w,h=.25,2.49+1.27*(n-1),1.5,.9
        elif n<=26: x,y,w,h=2.015+(n-15)*1.27,20.25,.9,1.5
        elif n<=40: x,y,w,h=17.75,2.49+1.27*(40-n),1.5,.9
        elif n<=49: x,y,w,h=10.3-(n-42)*.8,7.61,.4,.8
        elif n<=55: x,y,w,h=4.9,8.61+(n-50)*.8,.8,.4
        elif n<=61: x,y,w,h=10.1,8.61+(61-n)*.8,.8,.4
        else: x,y,w,h=13-(n-62)*1.27,.25,.9,1.5
        mod.append((str(n),p['pad'],net,x-9,y-10.25,w,h,'smd'))
    # Espressif Fig. 11-2. Perimeter = 14 + 12 + 14 + 3. Verify corners
    # and the inner-array direction independently of the generation formulas.
    centres={int(p[0]):(round(p[3]+9,3),round(p[4]+10.25,3)) for p in mod}
    for pin,at in {1:(.25,2.49),14:(.25,19),15:(2.015,20.25),26:(15.985,20.25),
                   27:(17.75,19),40:(17.75,2.49),42:(10.3,7.61),49:(4.7,7.61),
                   50:(4.9,8.61),55:(4.9,12.61),56:(10.1,12.61),61:(10.1,8.61),
                   62:(13,.25),63:(11.73,.25),64:(10.46,.25)}.items():
        require(centres[pin]==at, 'WROOM-1U pad '+str(pin))
    require(len([p for p in mod if p[0]=='41'])==9,'U2 EP windows')
    ram=[]
    for p in records('fpga/sdram_pins.csv'):
        ram.append((p['ball'],p['pin'],p['signal'],float(p['x_mm']),float(p['y_mm']),.4,.4,'bga'))
    require(len(ram)==54,'RAM package')
    require({a[2] for a in ram if a[2].startswith('SDRAM_')}==
            {a[2] for a in chips if a[2].startswith('SDRAM_')}, 'SDRAM net mismatch')
    # schematic section: position of first unit, max pins per unit, units per row
    parts=[('J7','JK_260',0,0,fingers,52),('U1','LFE5U-25F-6BG381C',34.5,18.5,chips,48),
           ('U2','ESP32-S31-WROOM-1U-N16R16V',14,19.5,mod,32),
           ('U3','IS42S16160J-6BLI',50,24,ram,54)]
    for i in range(8):
        parts.append(('TP%d'%(i+1),'Probe',56+2.5*(i%4),10+3.2*(i//4),
                      [('1','TP','AIN%d'%i,0,0,1.3,1.3,'probe')],1))
    parts.extend(circuits())
    return parts

def netname(net):
    return net if net.startswith('unconnected-(') else '/'+net


def netted(parts):
    # KiCad generates a distinct one-terminal net for each intentionally unused pad.
    for ref,key,x,y,pads,size in parts:
        resolved=[]
        for num,name,net,*geo in pads:
            if not net:
                suffix={'U1':'H','U2':'B','U3':''}[ref]
                net=f'unconnected-({ref}{suffix}-{name}-Pad{num})'
            resolved.append((num,name,net,*geo))
        yield ref,key,x,y,resolved,size


def copper_pad(p,netid=None):
    number,_,net,x,y,w,h,kind=p
    if kind in ('mux','rc','gate') and netid:
        # Bottom placement with pin 1 mirrored vertically in top projection.
        y=-y
    face='B' if (kind in ('mux','rc','gate') and netid) or kind=='probe' or (kind=='edge' and int(number)%2==0) else 'F'
    layers=f'"{face}.Cu" "{face}.Mask"'
    if kind in ('smd','bga','mux','rc','gate'): layers+=f' "{face}.Paste"'
    mode='connect' if kind=='edge' else 'smd'
    shape='circle' if kind in ('bga','probe') else 'rect'
    extra=f' (net {netid[net]} "{netname(net)}")' if netid and net else ''
    if kind=='mux':
        shape='roundrect'
        extra+=' (roundrect_rratio 0.25)'
    return f'(pad "{number}" {mode} {shape} (at {pair(x,y)}) (size {pair(w,h)}) (layers {layers}){extra})'

def pcb_footprint(part,netid=None):
    ref,key,x,y,pads,_=part
    label=ref if netid else 'REF**'
    face='B' if key=='Probe' or (netid and pads[0][-1] in ('mux','rc','gate')) else 'F'
    code=[f'(footprint "{"JK:" if netid else ""}{key}"']
    if not netid:code+=['(version 20240108) (generator "jk_cad")']
    code+=[f'(layer "{face}.Cu")']
    if netid: code+=[f'(uuid "{uid("pcb"+ref)}") (at {pair(95+x,145-y)})']
    code+=[f'(property "Reference" "{label}" (at 0 0) (layer "{face}.Fab") (effects (font (size .7 .7) (thickness .1))))',
           f'(property "Value" "{key}" (at 0 1.1) (layer "{face}.Fab") (hide yes) (effects (font (size .6 .6) (thickness .1))))']
    if netid:code+=[f'(path "/{uid(ref+"-1")}")']
    code+=['(attr smd)']
    if pads[0][-1] in ('mux','rc','gate'):
        code=[line.replace('(size .7 .7) (thickness .1)','(size .26 .26) (thickness .045)') for line in code]
    if face=='B':
        code=[line.replace('(thickness .1))))','(thickness .1)) (justify mirror)))') for line in code]
        code=[line.replace('(thickness .045))))','(thickness .045)) (justify mirror)))') for line in code]
    code.extend(copper_pad(p,netid) for p in pads)
    if ref in ('U1','U2','U3'):
        w,h={'U1':(17,17),'U2':(18,20.5),'U3':(8,8)}[ref]
        code+=[f'(fp_rect (start {pair(-w/2,-h/2)}) (end {pair(w/2,h/2)}) (stroke (width 0.12) (type default)) (fill none) (layer "F.Fab"))',
               f'(fp_circle (center {pair(-w/2+1,-h/2+1)}) (end {pair(-w/2+1.3,-h/2+1)}) (stroke (width 0.12) (type default)) (fill none) (layer "F.Fab"))']
    code+=[')']
    return '\n'.join(code)

def board(parts,envelopes):
    parts=list(netted(parts))
    nets=sorted(set(p[2] for *_,pads,size in parts for p in pads if p[2]))
    netid={s:i for i,s in enumerate(nets,1)}
    code=['(kicad_pcb (version 20240108) (generator "jk_cad")',
          f'(general (thickness {G["thickness"]})) (paper "A4")',
          '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (40 "Dwgs.User" user "User.Drawings") (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))',
          '(setup (pad_to_mask_clearance 0)) (net 0 "")']
    code.extend(f'(net {i} "{netname(s)}")' for s,i in netid.items())
    code.extend(pcb_footprint(p,netid) for p in parts)
    def xy(x,y): return pair(95+x,145-y)
    def line(a,b):
        code.append(f'(gr_line (start {xy(*a)}) (end {xy(*b)}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts"))')
    def arc(a,m,b):
        code.append(f'(gr_arc (start {xy(*a)}) (mid {xy(*m)}) (end {xy(*b)}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts"))')
    k=G['key_x']
    line((0,H),(W,H))
    for sign in (1,-1):
        a=lambda x,y: (x if sign==1 else W-x,y)
        x=G['hole_x'];y=G['hole_y']
        code.append(f'(gr_circle (center {xy(*a(x,y))}) (end {xy(*a(x+G["hole_d"]/2,y))}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))')
        line(a(0,H),a(0,22));line(a(0,22),a(1.2,22))
        arc(a(1.2,22),a(1.553553,21.853553),a(1.7,21.5))
        line(a(1.7,21.5),a(1.7,18.5))
        arc(a(1.7,18.5),a(1.553553,18.146447),a(1.2,18))
        line(a(1.2,18),a(0,18));line(a(0,18),a(0,.2))
        line(a(0,.2),a(.2,0));line(a(.2,0),(k-sign*.5,0))
        line((k-sign*.5,0),(k-sign*.5,3.5))
    arc((k-.5,3.5),(k,4),(k+.5,3.5))
    for p in envelopes:
        x,y,w,h=(p[q] for q in 'xywh')
        layer=p['side']+'.Fab'
        code.append(f'(gr_rect (start {xy(x,y+h)}) (end {xy(x+w,y)}) (stroke (width 0.1) (type dash)) (fill none) (layer "{layer}"))')
        if p['ref'] in ('U1','U2','U3'):continue
        text=p['ref']+' '+p['label'] if w>7 else p['ref']
        mirror=' (justify mirror)' if p['side']=='B' else ''
        code.append(f'(gr_text "{text}" (at {xy(x+w/2,y+h/2)} 0) (layer "{layer}") (effects (font (size .65 .65) (thickness .10)){mirror}))')
    code.append(f'(gr_text "JK  /  CUSTOM 5V    NOT DDR4    /    A0  UNROUTED" (at {xy(W/2,H+4)}) (layer "Dwgs.User") (effects (font (size 1.5 1.5) (thickness .2))))')
    code.append(')')
    return '\n'.join(code)+'\n'

def font(size=1.27,justify='',hide=False):
    return (f'(effects (font (size {size} {size}))'
            + (f' (justify {justify})' if justify else '') + (' hide' if hide else '')+')')


def schematic(parts):
    title='JK  /  A0     PIN + MECHANICAL STUDY     |     NOT FOR FABRICATION'
    code=[f'(kicad_sch (version 20231120) (generator "jk_cad") (uuid "{ROOTID}") (paper "A0")',
          f'(title_block (title "{title}") (rev "A0"))']
    libs={}
    def text(x,y,label,size=2):
        code.append(f'(text "{label}" (exclude_from_sim no) (at {pair(x,y)} 0) {font(size,"left")} (uuid "{uid(str(x)+str(y)+label)}"))')
    text(31,16,title,3.6)
    text(31,25,'Custom 5V edge.  Do not insert into a computer.   EDGE_ = connector side of switch.   ESP_ / FPGA_ = isolated domains.   Open labels await peripheral sheets.',1.9)
    pos=0
    for ref,key,_,_,pads,count in parts:
        pins=list({p[0]:p for p in pads}.values())
        if ref=='U1':pins.sort(key=lambda p:(p[2] or 'zz',p[1],p[0]))
        symbol=[f'(symbol "{key}" (pin_names (offset 1)) (in_bom yes) (on_board yes)',
                f'(property "Reference" "{ref.rstrip("0123456789")}" (at 0 3.81 0) {font()})',
                f'(property "Value" "{key}" (at 0 1.27 0) {font()})',
                f'(property "Footprint" "JK:{key}" (at 0 0 0) {font(hide=True)})']
        for start in range(0,len(pins),count):
            unit=start//count+1
            batch=pins[start:start+count]
            tag=f'{ref}-{unit}'
            if ref in ('U9','U10','U11','C9','C10','C11') or ref.startswith('R20'):
                idx=(int(ref[1:])-201)//2 if ref[0]=='R' else int(ref[1:])-9
                level=0 if ref[0]=='U' else 3 if ref[0]=='C' else 1+(int(ref[1:])-201)%2
                px=1.27*764
                py=1.27*(78+idx*95+level*17)
            elif pads[0][-1] in ('mux','rc','gate'):
                idx=int(ref[1:])-130
                px=1.27*(62+idx%7*128)
                py=1.27*(439+idx//7*66+{'U':0,'R':21,'C':34}[ref[0]])
            elif count==1:
                px,py=1.27*(55+(int(ref[2:])-1)*66),1.27*374
            else:
                px,py=1.27*(65+pos%5*130),1.27*(61+pos//5*83)
                pos+=1
            h=((len(batch)+1)//2-1)*1.27
            w=15.24 if count>1 else 5.08
            symbol+=[f'(symbol "{key}_{unit}_1" (rectangle (start {pair(-w,h+2.54)}) (end {pair(w,-h-2.54)}) (stroke (width 0.254) (type default)) (fill (type background)))']
            inst=[f'(symbol (lib_id "JK:{key}") (at {pair(px,py)} 0) (unit {unit}) (in_bom yes) (on_board yes) (uuid "{uid(tag)}")',
                  f'(property "Reference" "{ref}" (at {pair(px,py-h-7.62)} 0) {font(1.65)})',
                  f'(property "Value" "{key}" (at {pair(px,py-h-5.08)} 0) {font()})',
                  f'(property "Footprint" "JK:{key}" (at {pair(px,py)} 0) {font(hide=True)})']
            for j,(num,pname,net,*_) in enumerate(batch):
                sx=(1 if j%2 else -1)*(w+5.08)
                sy=h-2.54*(j//2)
                kind='no_connect' if not net else 'passive'
                symbol.append(f'(pin {kind} line (at {pair(sx,sy)} {180 if sx>0 else 0}) (length 5.08) (name "{pname}" {font(1)}) (number "{num}" {font(1)}))')
                inst.append(f'(pin "{num}" (uuid "{uid(tag+"-pin"+num)}"))')
                if not net:continue
                x,y=px+sx,py-sy
                end=x+(5.08 if sx>0 else -5.08)
                code.append(f'(wire (pts (xy {pair(x,y)}) (xy {pair(end,y)})) (stroke (width 0) (type default)) (uuid "{uid(tag+"wire"+num)}"))')
                just='left' if sx>0 else 'right'
                code.append(f'(label "{net}" (at {pair(end,y)} {0 if sx>0 else 180}) {font(1.27,just+" bottom")} (uuid "{uid(tag+"label"+num)}"))')
            inst.append(f'(instances (project "{PROJECT}" (path "/{ROOTID}" (reference "{ref}") (unit {unit})))))')
            symbol.append(')')
            code.append('\n'.join(inst))
        symbol.append(')')
        libs[key]='\n'.join(symbol)
    text(920,49,'HMI    /    hardware OR    /    R, G, B',2.6)
    text(920,58,'Outputs go to U139. Local LED and driver circuits pending.',1.75)
    text(31,439,'ADC PROBE POINTS   /   one signal source per channel, common with edge input',2.2)
    text(31,510,'PRELIMINARY   /   Signal naming and pin connectivity only.  Passive pins are for package planning.  Power control, muxes, decoupling and peripheral circuits pending.',2)
    text(31,523,'SWITCHES   /   47k disable pull-up and 100n local bypass per switch.  BASE_ID = qualified active high.  Enable drivers pending.',2)
    lib='\n'.join(libs.values())
    embedded='\n'.join(v.replace('(symbol "'+k+'"','(symbol "JK:'+k+'"',1) for k,v in libs.items())
    code.insert(2,'(lib_symbols\n'+embedded+')')
    code.append('(sheet_instances (path "/" (page "1"))))')
    return '\n'.join(code)+'\n','(kicad_symbol_lib (version 20231120) (generator "jk_cad")\n'+lib+')\n'


def generate(folder):
    rows=interfaces()
    mech=placement()
    verify(mech,rows)
    parts=part_data(rows)
    split=folder/'JK.pretty'
    split.mkdir(parents=True,exist_ok=True)
    sch,symbols=schematic(parts)
    files={PROJECT+'.kicad_sch':sch,'JK.kicad_sym':symbols,
           PROJECT+'.kicad_pcb':board(parts,mech),
           PROJECT+'.kicad_pro':json.dumps({'meta':{'filename':PROJECT+'.kicad_pro','version':1},
                                            'sheets':[[ROOTID,'Main']]},indent=2)+'\n'}
    files[PROJECT+'.kicad_dru']='''(version 1)
(rule "J7 nominal pitch 0.50 minus pad 0.35. Confirm fab tolerance before routing."
  (condition "A.memberOfFootprint('J7') && B.memberOfFootprint('J7') && A.Type == 'Pad' && B.Type == 'Pad'")
  (constraint clearance (min 0.15mm)))
'''
    for category,tail in [('fp','pretty'),('sym','kicad_sym')]:
        files[category+'-lib-table']=f'({category}_lib_table (version 7)\n  (lib (name "JK")(type "KiCad")(uri "${{KIPRJMOD}}/JK.{tail}")(options "")(descr "A0 package trial"))\n)\n'
    for part in parts:
        files['JK.pretty/'+part[1]+'.kicad_mod']=pcb_footprint(part)+'\n'
    for name,body in files.items():
        existing=folder/name
        if existing.exists() and existing.read_text()!=body:
            raise SystemExit('Refusing to overwrite existing work. Generate into a fresh output directory: '+str(existing))
    for name,body in files.items():
        if not (folder/name).exists(): (folder/name).write_text(body)
    print('Wrote or checked',len(files),'KiCad files in',folder)


if __name__=='__main__':
    generate(Path(sys.argv[1]) if len(sys.argv)>1 else HW/'kicad')
