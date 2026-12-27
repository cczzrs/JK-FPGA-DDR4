"""导入编辑器保存的 SVG 或 JSON：拖动过的元件保持原位，其余可移动元件重排，并重分引脚。
用法：python3 adjust14.py 文件.svg [间距mm=0.30]。结果写入 placement.csv，原坐标备份为 placement-before.csv。"""
from pins14 import *
import html as _h,shutil
def draft(path):
    t=Path(path).read_text(encoding='utf-8')
    if t.lstrip().startswith('<'):
        m=re.search(r'<metadata\b[^>]*id="draft"[^>]*>([^<]*)</metadata>',t);assert m,'不是本编辑器保存的可编辑 SVG';t=_h.unescape(m[1])
    d=json.loads(t);assert d.get('format')=='jk-fpga-14-xy/1',('版本不符',d.get('format'));return d
def moved(base,ch):
    out={}
    for k,(s,x,y,r,lock) in ch.items():
        b,_,_,a=base[k];x0,y0=base[k][1:3]
        if (s,r)==(b,0) and abs(x-x0)<1e-4 and abs(y-y0)<1e-4:continue   # 只改了锁定状态
        out[k]=(s,x,y,int((a+(0 if s==b else 180)-(1 if s=='F' else -1)*r+720)%360))
    return out
def carry(base,mv):
    """固定件移动时，它的安装避让区和随动元件一起平移。"""
    tag={'J1':'USB courtyard','J2':'USB courtyard','J3':'J3 courtyard','J6':'BAT courtyard','SW1':'DIP courtyard','SW5':'SW5 rear','SW6':'button access','SW7':'button access','SW8':'button access','JF':'FPC'}
    grp={'U1':[f'C{i}' for i in range(2000,2021)]}
    for k,(s,x,y,a) in mv.items():
        o=base[k];dx,dy=x-o[1],y-o[2];turn=(s,a%360)!=(o[0],o[3]%360)
        if k in fixed:
            l,d_,w,h=box(k,*o[1:])
            for i,(t,X,Y,p,q,n) in enumerate(list(obst)):
                own=n==k+' plated/locating' or (n==tag.get(k) and X<l+w and X+p>l and Y<d_+h and Y+q>d_)
                if own and not turn:obst[i]=(t,X+dx,Y+dy,p,q,n)
                elif own:obst[i]=(t,0,0,.001,.001,'空');print('提示：',k,'已旋转或换面，安装避让区改按焊端外扩 0.30 mm')
            if turn:
                e=box(k,x,y,a);obst.append((s,e[0]-.3,e[1]-.3,e[2]+.6,e[3]+.6,k+' 避让'))
            for g in grp.get(k,[]):
                if g not in mv and not turn:c=fixed[g];fixed[g]=(c[0],c[1]+dx,c[2]+dy,c[3])
            if k=='JF' and not turn:
                import place14;x0,y0,w0,h0=place14.LOW;place14.LOW=(x0+dx,y0+dy,w0,h0)
        fixed[k]=(s,x,y,a)
def hits():
    r=[];q=list(fixed)
    for i,a in enumerate(q):
        for b in q[:i]:
            if fixed[a][0]==fixed[b][0]:
                e,f=box(a,*fixed[a][1:]),box(b,*fixed[b][1:])
                if min(e[0]+e[2],f[0]+f[2])-max(e[0],f[0])>1e-4 and min(e[1]+e[3],f[1]+f[3])-max(e[1],f[1])>1e-4:r.append((a,b))
    return r
if __name__=='__main__':
    dr=draft(sys.argv[1]);gap=float(sys.argv[2]) if len(sys.argv)>2 else .3;base=load();mv=moved(base,dr['changes']);print('你移动了',len(mv),'件：',' '.join(sorted(mv)))
    carry(base,mv);x=hits()
    if x:sys.exit('你摆放的元件互相重叠，先调开：'+str(x))
    start={k:v for k,v in base.items() if k not in fixed};g,ch=assign({**base,**fixed});L=links(g,ch['fpga'])
    for s in (gap,gap-.05,gap-.1):
        pos=solve(L,10,s,3,start=start,cool=1,soft=22,T0=3)
        if pos:break
        print('间距',round(s,2),'放不下，放宽再试')
    else:sys.exit('放不下，请给小件多留些空间')
    shutil.copy(D/'placement.csv',D/'placement-before.csv');pos=orient(pos);save(pos);print('间距',round(s,2),'已写入 placement.csv');print(summary(pos,*assign(pos)))
