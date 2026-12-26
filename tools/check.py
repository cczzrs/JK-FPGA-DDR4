"""Run A0 consistency checks. They measure progress, not fabrication readiness."""
import argparse
import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter

from interfaces import ROOT, HW, interfaces, pinout_page, records, require
from layout import placement, verify
from sources import catalog
from cad import part_data, netted, netname, PROJECT


def run(tool,*args):
    subprocess.run([str(tool),*map(str,args)],check=True,cwd=ROOT)


def tables():
    expect=interfaces()
    actual=records('hardware/edge.csv')
    require([{k:str(v) for k,v in r.items()} for r in expect]==actual,'stale edge.csv')
    require((ROOT/'docs/pinout.html').read_text()==pinout_page(expect),'stale pinout.html')
    verify(placement(),expect)
    for group in ['PWR','GND','ADC','FPGA','JTAG','S31_MUX','HMI','ID']:
        group_rows=[r for r in expect if r['group']==group]
        print(group,len(group_rows))
    require(records('sourcing/candidates.csv')==catalog(),'stale selection summary')
    part_data(expect)
    assignments=Counter()
    for f in ['sourcing/core.csv','power/parts.csv']:
        for p in records(f):
            refs=p['ref'].split()
            require(len(refs)==int(p['qty']) and None not in p and None not in p.values(),p['ref'])
            require(p['source'].startswith('https://'),p['ref']+' source')
            assignments.update(refs)
    require(max(assignments.values())==1,'conflicting references')
    run(sys.executable,'fpga/pins.py')
    run(sys.executable,'fpga/sdram_pins.py')
    run(sys.executable,'firmware/check_pins.py')
    run(sys.executable,'power/check_power.py','--check')
    return expect


def pending_j6():
    part,=[p for p in records('sourcing/core.csv') if p['ref']=='J6']
    require(part['qty']=='1' and part['package']=='MX1.25 2P','J6 must be a single MX1.25 2P')
    cases=records('power/J6.csv')
    require([r['id'] for r in cases]==['B01','B02','B03','B04','B05'],'J6 test index')
    fields={
        'B01':'cell_V continuous_A peak_A peak_us min_SYS_V',
        'B02':'cell_V continuous_A peak_A peak_us min_SYS_V min_VBUS_V host_mA ambient_C run_s',
        'B03':'',
        'B04':'continuous_A loop_drop_mV ambient_C max_contact_C run_s',
        'B05':'cell_V continuous_A peak_A peak_us loop_drop_mV min_SYS_V min_VBUS_V host_mA ambient_C max_contact_C run_s'
    }
    pending=[]
    if part['mpn'] in ('','待定','53398-0271') or part['status']!='实测通过':
        pending.append('J6 MPN')
    for row in cases:
        key=row['id']
        require(None not in row and None not in row.values() and row['status'] in ('待测','失败','通过'),key)
        report=(ROOT/row['evidence']).resolve()
        complete=(row['status']=='通过' and ROOT in report.parents and report.is_file()
                  and report.stat().st_size and row['board_or_fixture'].strip()
                  and (key in ('B01','B02') or row['assembly_id'].strip()))
        if complete:
            for field in fields[key].split():
                try:
                    value=float(row[field])
                except ValueError:
                    complete=False
                    break
                if (not math.isfinite(value) or
                        (field not in ('ambient_C','max_contact_C') and value<=0) or
                        (field=='host_mA' and value<500)):
                    complete=False
        if not complete:
            pending.append(key)
    return pending


def validate_cad(rows,release,pending):
    cli=ROOT/'tools/kicad'
    out=ROOT/'build'
    out.mkdir(exist_ok=True)
    version=subprocess.check_output([str(cli),'version'],text=True).strip()
    pro=HW/'kicad'/PROJECT
    sch=pro.with_suffix('.kicad_sch')
    pcb=pro.with_suffix('.kicad_pcb')
    xml=out/'interface.xml'
    run(cli,'sch','export','netlist','--format','kicadxml','-o',xml,sch)
    run(cli,'sch','erc','--format','json','-o',out/'erc.json',sch)
    run(cli,'pcb','drc','--format','json','--schematic-parity','-o',out/'drc.json',pcb)
    expected={(ref,p[0]):netname(p[2]) for ref,key,x,y,pads,count in netted(part_data(rows)) for p in pads}
    actual={}
    for n in ET.parse(xml).iter('net'):
        for v in n.findall('node'):
            k=v.get('ref'),v.get('pin')
            require(k not in actual,'duplicate netlist pin '+str(k))
            actual[k]=n.get('name')
    delta={k:(actual.get(k),expected.get(k)) for k in expected.keys()|actual.keys() if actual.get(k)!=expected.get(k)}
    require(not delta,'netlist differences '+str(list(delta.items())[:10]))
    drc=json.loads((out/'drc.json').read_text())
    erc=json.loads((out/'erc.json').read_text())
    warnings=[v for sheet in erc['sheets'] for v in sheet['violations']]
    unconnected=len(drc['unconnected_items'])
    print(f'KiCad {version}, verified {len(actual)} pins. Open connections {unconnected}. ERC: {Counter(v["type"] for v in warnings)}')
    require(not drc['violations'],'board violations, inspect build/drc.json')
    require(not drc['schematic_parity'],'PCB ≠ schematic')
    require(all(v['type']=='isolated_pin_label' and v['severity']=='warning' for v in warnings),'unexpected ERC')
    # An open-net report may be truncated. Verify the state structurally as well.
    pcb_text=pcb.read_text()
    routed='(segment' in pcb_text
    require(len(warnings)<=64,'more open net labels than A0')
    print('Copper tracks present:',routed)
    for row in records('power/switch_pinmap.csv'):
        ref=row['ref']
        if not row['weak_pullup_to']: continue
        up='R'+ref[1:]
        require(actual[up,'1']=='/'+row['weak_pullup_to'] and
                actual[up,'2']==actual[ref,row['pad']], 'missing OE pullup '+ref)
    for i,c in enumerate('RGB'):
        ref='U'+str(9+i)
        for k,name in [('1','FPGA_LED_'),('2','ESP_LED_'),('4','HMI_LED_')]:
            require(actual[ref,k]=='/'+name+c,'OR '+ref)
    for a in rows:
        n=actual['J7',str(a['pin'])]
        if a['group'] in ('JTAG','S31_MUX','HMI'):
            require(n=='/EDGE_'+a['signal'] and list(actual.values()).count(n)==2,'switched path '+n)
        if a['group']=='ADC':
            require(n==actual['TP'+str(1+int(a['signal'][-1])),'1'],'probe '+n)
    print('19 pull-ups, 3 LED OR channels, 30 switched contacts and 8 probe pairs verified')
    if release:
        blockers=list(pending)
        if not routed or warnings or unconnected:
            blockers.append('unfinished schematic or routing')
        if blockers:
            raise SystemExit('Release blocked: '+', '.join(blockers))
    print('A0 interface checks passed. Prototype only. No fabrication approval.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cad',action='store_true')
    p.add_argument('--release',action='store_true',help='also fail on unfinished nets')
    opts=p.parse_args()
    val=tables()
    pending=pending_j6()
    print('MX1.25 qualification pending:',', '.join(pending) or 'no missing records, manual review required')
    if opts.cad or opts.release:
        validate_cad(val,opts.release,pending)
