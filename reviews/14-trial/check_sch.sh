#!/bin/sh
# 原理图检查：ERC、逐脚比对、脚号与封装焊盘比对。不改任何工程文件。用法：check_sch.sh [工程目录，缺省 design/kicad]
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); K=${1:-$R/design/kicad}; B=$R/build/14; mkdir -p "$B"
"$H/kicad.sh" sch erc --format json --severity-all -o "$B/erc.json" "$K/JK14.kicad_sch" >/dev/null 2>&1 &
"$H/kicad.sh" sch export netlist --format kicadxml -o "$B/net.xml" "$K/JK14.kicad_sch" >/dev/null 2>&1 &
wait
python3 -B "$H/schcheck14.py" "$B/net.xml"; e=$?
python3 -B - "$B" "$K" <<'P' || e=1
import json,sys,re,glob,os,collections,xml.etree.ElementTree as E
B,K=sys.argv[1:];d=json.load(open(B+'/erc.json'));v=[x for s in d['sheets'] for x in s['violations']]
print('ERC',dict(collections.Counter(x['severity'] for x in v)) or '0 违规')
for x in v[:10]:print('  ',x['severity'],x['type'],x['items'][0]['description'] if x['items'] else '')
t=E.parse(B+'/net.xml');pads={os.path.basename(f)[:-10]:{p for p in re.findall(r'\(pad "([^"]*)"',open(f).read()) if p} for f in glob.glob(K+'/JK14.pretty/*')};pins=collections.defaultdict(set)
for n in t.iter('net'):
    for x in n.iter('node'):pins[x.get('ref')].add(x.get('pin'))
bad=[c.get('ref') for c in t.iter('comp') if c.findtext('footprint') and pins[c.get('ref')]!=pads.get(c.findtext('footprint').split(':')[-1])]
print('脚号与焊盘不符',bad);sys.exit(bool(bad) or any(x['severity']=='error' for x in v))
P
exit $e
