from nets14 import *
FRONT=set((__import__('os').environ.get('FRONT') or '').split())
REAR={'U140','U141','U142','U130','U149','U136','D3000','D3001'}
ROOM=collections.Counter()
for _a,_b,_w in links():
    for p_,q_ in ((_a,_b),(_b,_a)):
        if isinstance(p_,str) and isinstance(q_,str) and p_ not in fixed and max(shape(q_,0)[2:])<1.6 and q_ not in fixed:ROOM[p_]+=1
ROOM={k:min(1.0,.15+.14*n) for k,n in ROOM.items()}
def solve(L,secs,gap,seed,start=None,only=None,cool=None,soft=0,T0=25):
    names=[k for k in lib if only is None or k in only or k in fixed];nm=set(names);L=[t for t in L if all(not isinstance(x,str) or x in nm for x in t[:2])];ix={k:i for i,k in enumerate(names)};u=lambda v:round(v*1000);o=[]
    Z=[(s,x,y,w,h,0) for s,x,y,w,h,k in obst]+[('F',*LOW,1),('B',*QUIET,2),('F',*ANT,1)]
    o.append(str(len(Z)));o+=[' '.join(map(str,('FB'.index(s),u(x),u(y),u(w),u(h),t))) for s,x,y,w,h,t in Z]
    tgt=collections.defaultdict(lambda:[0,0,0])
    known={**fixed,**(start or {})}
    for _ in range(4):
        acc=collections.defaultdict(lambda:[0,0,0])
        for a,b,w in L:
            for p,q in ((a,b),(b,a)):
                if not isinstance(p,str) or p in known:continue
                if isinstance(q,str):
                    if q in known:x,y=known[q][1:3]
                    elif tgt[q][2]:x,y=tgt[q][:2]
                    else:continue
                else:x,y=q[:2]
                t=acc[p];t[0]+=w*x;t[1]+=w*y;t[2]+=w
        for k,t in acc.items():tgt[k]=[t[0]/t[2],t[1]/t[2],1]
    o.append(str(len(names)))
    for k in names:
        w,h,p,q=shape(k,0);fx=k in fixed;z=float(lib[k]['z'] or 0)
        dx,dy=offset(k)
        if k in fixed:
            s,x,y,a=fixed[k];l,d,p,q=box(k,x,y,a);x,y,a=l+p/2,d+q/2,0
        elif start and k in start:s,x,y,a=start[k];fx=2
        else:s,x,y,a='F' if k=='U1030' or k[0]=='T' else 'B',*(tgt[k][:2] if tgt[k][2] else (30,20)),0
        mask=1 if k=='U1030' else 3 if k[0]=='T' or k in FRONT else 2   # LOGIC 在正面，其余可移动元件都在背面
        if only and not fx:p+=ROOM.get(k,.2);q+=ROOM.get(k,.2)
        if z>2:mask=1
        cls=0 if k[0]!='U' else 1
        o.append(' '.join(map(str,(k,u(p),u(q),u(z),mask,cls,int(fx),'FB'.index(s),u(x),u(y),a%180))))
    M=[]
    for a,b,w in L:
        if not isinstance(a,str):a,b=b,a
        if isinstance(b,str) and a in fixed and b in fixed:continue
        if a in fixed and isinstance(b,str):a,b=b,a
        if isinstance(b,str) and b not in fixed:M.append(f'{ix[a]} {ix[b]} 0 0 -1 {w}')
        elif isinstance(b,str):s,x,y,_=fixed[b];M.append(f"{ix[a]} -1 {u(x)} {u(y)} {-1 if b in('U1','U2') else 'FB'.index(s)} {w}")
        else:M.append(f'{ix[a]} -1 {u(b[0])} {u(b[1])} {b[2]} {w}')
    o.append(str(len(M)));o+=M
    r=subprocess.run([B/'sa',str(secs),str(round(gap*1000)),str(seed),str(int(bool(start) if cool is None else cool)),str(soft),str(T0)],input='\n'.join(o),text=True,capture_output=True)
    print(r.stderr.strip()[-300:],flush=True)
    if r.returncode:return None
    pos=dict(fixed)
    for t in r.stdout.splitlines():
        k,s,x,y,a=t.split();pos[k]=('FB'[int(s)],int(x)/1000,int(y)/1000,int(a))
    return pos
def save(pos,name='placement.csv'):
    rows=[]
    for k in lib:
        s,x,y,a=pos[k];w,h,p,q=shape(k,a);l,d,p,q=box(k,x,y,a);r=bom[k]
        rows.append(dict(ref=k,side=s,cx=round(x,5),cy=round(y,5),kicad_angle_deg=a,width=w,depth=h,z=lib[k]['z'],envelope_w=p,envelope_d=q,x_min=round(l,5),y_min=round(d,5),x_max=round(l+p,5),y_max=round(d+q,5),status=r['status'],kind=lib[k]['kind'],group=r['group'],mpn=r['mpn'],role=r['role'],pattern=lib[k]['pattern']))
    write(D/name,rows)
def load(name='placement.csv'):return {r['ref']:(r['side'],float(r['cx']),float(r['cy']),int(r['kicad_angle_deg'])) for r in read(D/name)}
SMALL=lambda k:k[0]=='T' or max(shape(k,0)[2:])<1.6
def two(L,gap,seed,t1=10,t2=18,room=.55):
    big=[k for k in lib if not SMALL(k)]
    a=solve(L,t1,room,seed,only=big)
    if not a:return None
    return solve(L,t2,gap,seed,start=a,cool=1)
if __name__=='__main__':
    gap=float(sys.argv[1]);secs=float(sys.argv[2]);seed=int(sys.argv[3])
    pos=two(links(),gap,seed)
    if pos:save(pos,f'../../build/14/try-{gap}-{seed}.csv')
