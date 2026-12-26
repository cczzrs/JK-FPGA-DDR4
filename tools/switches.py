"""TI land patterns: SCDS391C p37 (RSV), SCDS255H p26 (RSW), top-view coordinates."""
from interfaces import records, require


def lands(usb):
    if usb:
        return [(-.55,-.2,.7,.2),(-.6,.2,.6,.2)]+[(x,.8,.2,.6) for x in (-.4,0,.4)]+[
                (.6,.2,.6,.2),(.6,-.2,.6,.2)]+[(x,-.8,.2,.6) for x in (.4,0,-.4)]
    along=[-.6,-.2,.2,.6]
    return ([(-.75,-.6,.7,.2)]+[(-.8,y,.6,.2) for y in along[1:]]+
            [(x,1.2,.2,.6) for x in along]+[(.8,-y,.6,.2) for y in along]+
            [(-x,-1.2,.2,.6) for x in along])


def circuits():
    pins=records('power/switch_pinmap.csv')
    require(len(pins)==298,'switch map')
    # Component-side projection of bottom components. Use a 4.5 x 4.5 mm cell.
    loc=[(13,25),(6.4,10.3),(10.9,10.3),(15.4,10.3),(17.5,25),
         (6.4,14.8),(10.9,14.8),(15.4,14.8),(6.4,19.3),(10.9,19.3),
         (21.4,10.3),(21.4,14.8),(21.4,19.3),(6.5,26.3),(6.5,30.8),
         (15.4,19.3),(20.7,36.6),(19.3,40.9),(14.5,40.9)]
    for number,(x,y) in enumerate(loc,130):
        ref=f'U{number}'
        table=sorted((p for p in pins if p['ref']==ref),key=lambda p:int(p['pad']))
        pads=lands(number==130)
        require([int(p['pad']) for p in table]==list(range(1,len(pads)+1)),ref)
        enable,=[p for p in table if p['weak_pullup_to']]
        vdd=enable['weak_pullup_to']
        require(vdd==next(p['net'] for p in table if p['pin'] in ('VCC','VDD')),ref+' supply')
        typ='TS3USB30ERSWR' if number==130 else 'TMUX1574RSVR'
        contacts=[(p['pad'],p['pin'],p['net'],*geo,'mux') for p,geo in zip(table,pads)]
        yield (ref,typ,x-.7,y,contacts,len(contacts))
        for kind,part,dy,net in [('R','47k_0402',1.0,enable['net']),('C','100n_0402',-1.0,'GND')]:
            lands_rc=[('1','1',vdd,-.48,0,.54,.64,'rc'),('2','2',net,.48,0,.54,.64,'rc')]
            yield (kind+str(number),part,x+1.45,y+dy,lands_rc,2)
    # TI DCK0005A, top view, SN74LVC1G32 data sheet table 4-1.
    for i,color in enumerate('RGB'):
        number=9+i
        x,y=47+6*i,24.5
        a,b,out='FPGA_LED_'+color,'ESP_LED_'+color,'HMI_LED_'+color
        pins=[('1','A',a,-1.1,-.65),('2','B',b,-1.1,0),('3','GND','GND',-1.1,.65),
              ('4','Y',out,1.1,.65),('5','VCC','HMI_SW_VDD',1.1,-.65)]
        yield ('U'+str(number),'SN74LVC1G32DCKR',x,y,[(*p,.95,.4,'gate') for p in pins],5)
        for ref,typ,dx,dy,n1,n2 in [('R'+str(201+2*i),'100k_0402',-.9,1.9,a,'GND'),
                                     ('R'+str(202+2*i),'100k_0402',.9,1.9,b,'GND'),
                                     ('C'+str(number),'100n_0402',1,-1.9,'HMI_SW_VDD','GND')]:
            yield (ref,typ,x+dx,y+dy,[('1','1',n1,-.48,0,.54,.64,'rc'),('2','2',n2,.48,0,.54,.64,'rc')],2)
