"""Build a Chinese reference/selection index without redistributing vendor PDFs."""
from interfaces import records,write_csv,require


def catalog():
    parts=[]
    for path in ('sourcing/core.csv','power/parts.csv'):
        for row in records(path):
            parts.append({key:row[key] for key in ('ref','qty','function','mpn','package','status','source','note')})
    for refs,desc,spec,role in [
        (['R'+str(i) for i in range(130,149)],'开关使能默认关断','47 kΩ','按漏电及门限核值'),
        (['C'+str(i) for i in range(130,149)],'开关旁路','100 nF','按有效容值核值'),
        (['C9','C10','C11'],'硬件 OR 去耦','100 nF','按有效容值核值'),
        (['R'+str(i) for i in range(201,207)],'OR 输入下拉','100 kΩ','按跨电源域漏电核值')]:
        parts.append(dict(ref=' '.join(refs),qty=str(len(refs)),function=desc,mpn=spec,package='0402',status='设计值/未订料',source='hardware/kicad/JK-A0.kicad_sch',note=role))
    names=[ref for p in parts for ref in p['ref'].split()]
    require(len(names)==len(set(names)),'duplicate BOM designator')
    require(all(len(p['ref'].split())==int(p['qty']) for p in parts),'BOM quantity')
    print(len(parts),'selection rows,',len(names),'references including blocked parts')
    return parts


if __name__=='__main__':
    write_csv('sourcing/candidates.csv',catalog())
