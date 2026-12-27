#!/bin/sh
# PCB 检查：坐标、网络、板框比对，然后跑 DRC 和原理图一致性。不改工程文件。用法：check_pcb.sh [工程目录，缺省 design/kicad]
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); K=$(cd "${1:-$R/design/kicad}" && pwd); B=$R/build/14/u1try
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
"$H/kicad.sh" sch export netlist --format kicadxml -o "$B/net.xml" "$K/JK14.kicad_sch" >/dev/null 2>&1 &
PYTHONPATH="$R/.tools/mech/solver" /usr/bin/python3 -B "$H/check_pcb.py" export & wait
$PY -B "$H/check_pcb.py" check "$K/JK14.kicad_pcb" 2>/dev/null; e=$?
"$H/kicad.sh" pcb drc --format json --severity-all --schematic-parity --units mm -o "$B/drc.json" "$K/JK14.kicad_pcb" >/dev/null 2>&1
python3 - "$B/drc.json" <<'P'
import json,sys,collections
d=json.load(open(sys.argv[1]))
for n,t in(('violations','DRC'),('schematic_parity','与原理图')):print(t,dict(collections.Counter((x['severity']+':'+x['type']) for x in d[n])) or '0 条')
print('未布线',len(d['unconnected_items']))
P
exit $e
