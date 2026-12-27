import sys
from pins14 import *
seed=int(sys.argv[1]);mode=sys.argv[2];soft=float(sys.argv[3]);secs=float(sys.argv[4])
P={k:v for k,v in load().items() if k in lib};J=json.load(open(D/'pins.json'));L=links(J['gpio'],J['ch']['fpga'])
hold={'U3','U4'} if 'h' in mode else set()
for k in hold|{k for k in P if P[k][0]=='F'}:fixed[k]=P[k]
free=[k for k in P if k not in fixed];front=[k for k in free if P[k][0]=='F'];assert not front,front
# 每颗芯片的去耦电容、反馈件加权，防止为了让位被挤远
W2=3.0 if 'w' in mode else 1.8
L=[(a,b,w*(W2 if isinstance(a,str) and isinstance(b,str) and {a[0],b[0]}&{'C'} and {a[0],b[0]}&{'U','X'} else 1)) for a,b,w in L]
pos=solve(L,secs,.3,seed,start={k:P[k] for k in free},cool=1,soft=soft,T0=float(sys.argv[5]))
if not pos:sys.exit(f'{seed} {mode} 无解')
pos=orient(pos);save(pos,f'../../build/14/u1try/t-{mode}-{seed}.csv')
xy=lambda Q,t:Q[t][1:3] if isinstance(t,str) else t[:2];c=lambda Q:sum(w*math.dist(xy(Q,a),xy(Q,b)) for a,b,w in L)
print(seed,mode,'代价',round(c(P)),'→',round(c(pos)),'移动超过 2 mm',sum(math.dist(pos[k][1:3],P[k][1:3])>2 for k in free))
