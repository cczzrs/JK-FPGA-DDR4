// 合法位置上的退火：移动、旋转、换面、同尺寸互换。单位 µm，坐标按正面投影。
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <map>
#include <random>
#include <string>
#include <vector>
using namespace std;
struct P{string k;int w,h,z,mask,cls;bool fix;int s,x,y,a;double ord=0;bool put=false;};           // w/h 为 0° 焊端外包，cls:0 普通 1 数字芯片 2 模拟芯片
struct L{int a,b;int x,y,s;double w;};                                   // b<0 时为定点 (x,y,s)
int G=150;struct R{int s,x,y,X,Y,t;};vector<R> zone;                     // t:0 禁放 1 限高 2 限数字芯片
vector<P> p;vector<L> l;vector<vector<int>> adj;
const int C=1000,NX=72,NY=47;vector<int> cell[2][NX][NY];
inline void ext(const P&q,int x,int y,int a,int&l0,int&d,int&r,int&u){int w=a%180?q.h:q.w,h=a%180?q.w:q.h;l0=x-w/2;r=x+w/2;d=y-h/2;u=y+h/2;}
template<class F>void cells(int l0,int d,int r,int u,F f){for(int i=max(0,l0/C);i<=min(NX-1,r/C);i++)for(int j=max(0,d/C);j<=min(NY-1,u/C);j++)f(i,j);}
void reg(int i,bool on){auto&q=p[i];int a,b,c,d;ext(q,q.x,q.y,q.a,a,b,c,d);cells(a,b,c,d,[&](int u,int v){auto&t=cell[q.s][u][v];if(on)t.push_back(i);else{auto z=find(t.begin(),t.end(),i);*z=t.back();t.pop_back();}});}
bool ok(int i,int s,int x,int y,int a,int skip=-1){auto&q=p[i];if(!(q.mask>>s&1))return false;int A,B,c,d;ext(q,x,y,a,A,B,c,d);
 if(A<300||B<7600||c>69300||d>44700)return false;
 for(auto&z:zone)if(z.s==s&&A<z.X&&c>z.x&&B<z.Y&&d>z.y){if(z.t==0)return false;if(z.t==1&&q.z>600)return false;if(z.t==2&&q.cls==1)return false;}
 bool g=true;cells(A-G,B-G,c+G,d+G,[&](int u,int v){if(!g)return;for(int j:cell[s][u][v]){if(j==i||j==skip)continue;auto&o=p[j];int e,f,h,k;ext(o,o.x,o.y,o.a,e,f,h,k);if(A<h+G&&c>e-G&&B<k+G&&d>f-G){g=false;return;}}});return g;}
inline double dist(double dx,double dy,bool cross,double w){double d=hypot(dx,dy)*.001;return d+.018*d*d+(cross?(w>=8?6:w>=2.9?2.2:1.1):0);}
double PEN=getenv("PEN")?atof(getenv("PEN")):6;double cost(int i){double s=0;auto&q=p[i];if(q.cls&&q.s==0)s+=PEN;for(int e:adj[i]){auto&t=l[e];if(t.b<0)s+=t.w*dist(q.x-t.x,q.y-t.y,t.s>=0&&t.s!=q.s,t.w);else{auto&o=p[t.a==i?t.b:t.a];s+=t.w*dist(q.x-o.x,q.y-o.y,q.s!=o.s,t.w);}}return s;}
double total(){double s=0;for(auto&q:p)if(!q.fix&&q.cls&&q.s==0)s+=PEN;for(auto&t:l){auto&q=p[t.a];if(t.b<0)s+=t.w*dist(q.x-t.x,q.y-t.y,t.s>=0&&t.s!=q.s,t.w);else{auto&o=p[t.b];s+=t.w*dist(q.x-o.x,q.y-o.y,q.s!=o.s,t.w);}}return s;}
// 重叠面积（mm²），全体两两比较，只用于大件软约束阶段
double over(int i,const vector<int>&all){auto&q=p[i];int A,B,c,d;ext(q,q.x,q.y,q.a,A,B,c,d);A-=G;B-=G;c+=G;d+=G;double s=0;
 auto ar=[&](int l0,int b,int r,int u){double w=min(c,r)-max(A,l0),h=min(d,u)-max(B,b);return w>0&&h>0?(w*h*1e-6+.15*min(w,h)*1e-3):0.;};
 for(auto&z:zone)if(z.s==q.s&&(z.t==0||(z.t==1&&q.z>600)||(z.t==2&&q.cls==1)))s+=1.5*ar(z.x-0,z.y,z.X,z.Y);
 static vector<int> seen;static int tick=0;if(seen.size()<p.size())seen.assign(p.size(),0);tick++;cells(A,B,c,d,[&](int u,int v){for(int j:cell[q.s][u][v]){if(j==i||seen[j]==tick)continue;seen[j]=tick;auto&o=p[j];int e,f,h,k;ext(o,o.x,o.y,o.a,e,f,h,k);s+=ar(e,f,h,k);}});return s;}
int main(int c,char**v){double secs=atof(v[1]);G=atoi(v[2]);mt19937_64 rng(atoi(v[3]));int resume=atoi(v[4]);
 int nz,n,m;cin>>nz;while(nz--){R r;int w,h;cin>>r.s>>r.x>>r.y>>w>>h>>r.t;r.X=r.x+w;r.Y=r.y+h;zone.push_back(r);}
 cin>>n;p.resize(n);for(auto&q:p){int f;cin>>q.k>>q.w>>q.h>>q.z>>q.mask>>q.cls>>f>>q.s>>q.x>>q.y>>q.a;q.fix=f==1;q.put=f==2;}
 cin>>m;l.resize(m);adj.resize(n);for(int i=0;i<m;i++){auto&t=l[i];cin>>t.a>>t.b>>t.x>>t.y>>t.s>>t.w;adj[t.a].push_back(i);if(t.b>=0)adj[t.b].push_back(i);p[t.a].ord+=t.w;if(t.b>=0)p[t.b].ord+=t.w;}
 auto U=[&]{return uniform_real_distribution<>(0,1)(rng);};
 vector<int> mv;for(int i=0;i<n;i++){if(p[i].fix)reg(i,true);else mv.push_back(i);}
 auto pre=[&]{for(int i:mv)if(p[i].put)reg(i,true);};if(!(c>5&&atof(v[5])>0))pre();
 if(c>5&&atof(v[5])>0){double soft=atof(v[5]);vector<int> all(n),un;iota(all.begin(),all.end(),0);for(int i:mv){un.push_back(i);reg(i,true);}double T0=c>6?atof(v[6]):25;
  auto t0=chrono::steady_clock::now();long it=0;double T=20,lam=1;while(true){if(it%500==0){double f=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/soft;if(f>=1)break;T=T0*pow(.1/T0,f);lam=2*pow(250,f);}it++;
   int i=un[rng()%un.size()];auto&q=p[i];P bak=q;double r=U();if(r<.12){int j=un[rng()%un.size()];auto&o=p[j];if(i==j||!(q.mask>>o.s&1)||!(o.mask>>q.s&1))continue;P b2=o;double b=cost(i)+cost(j)+lam*(over(i,all)+over(j,all));reg(i,false);reg(j,false);swap(q.s,o.s);swap(q.x,o.x);swap(q.y,o.y);
     auto cl=[&](P&t){int w=t.a%180?t.h:t.w,h=t.a%180?t.w:t.h;t.x=min(max(t.x,300+w/2),69300-w/2);t.y=min(max(t.y,7600+h/2),44700-h/2);};cl(q);cl(o);reg(i,true);reg(j,true);
     double d=cost(i)+cost(j)+lam*(over(i,all)+over(j,all))-b;if(d>0&&U()>=exp(-d/T)){reg(i,false);reg(j,false);q=bak;o=b2;reg(i,true);reg(j,true);}continue;}
   double b=cost(i)+lam*over(i,all);reg(i,false);if(r<.8){double k=200*pow(60,U());q.x+=(int)((U()*2-1)*k);q.y+=(int)((U()*2-1)*k);if(U()<.15)q.a=90-q.a%180;}
   else{auto&t=l[adj[i].empty()?0:adj[i][rng()%adj[i].size()]];int X=t.x,Y=t.y;if(!adj[i].empty()&&t.b>=0){auto&o=p[t.a==i?t.b:t.a];X=o.x;Y=o.y;}q.x=X+(int)((U()*2-1)*5000);q.y=Y+(int)((U()*2-1)*5000);if(U()<.4&&(q.mask>>(q.s^1)&1))q.s^=1;if(U()<.5)q.a=90-q.a%180;}
   int w=q.a%180?q.h:q.w,h=q.a%180?q.w:q.h;q.x=min(max(q.x,300+w/2),69300-w/2);q.y=min(max(q.y,7600+h/2),44700-h/2);q.x=(q.x+25)/50*50;q.y=(q.y+25)/50*50;
   reg(i,true);double d=cost(i)+lam*over(i,all)-b;if(d>0&&U()>=exp(-d/T)){reg(i,false);q=bak;reg(i,true);}}
  double ov=0;for(int i:un)ov+=over(i,all);cerr<<"soft "<<it<<" cost "<<total()<<" overlap "<<ov<<endl;for(int i:un){p[i].put=false;reg(i,false);}}
 {sort(mv.begin(),mv.end(),[&](int a,int b){double A=(double)p[a].w*p[a].h,B=(double)p[b].w*p[b].h;return A!=B?A>B:p[a].ord>p[b].ord;});int fail=0;
  auto big=[&](int i){return min(p[i].w,p[i].h)>700;};
  for(int pass=0;pass<3;pass++)for(int i:mv){auto&q=p[i];if(q.put||(pass==0)!=big(i))continue;if(ok(i,q.s,q.x,q.y,q.a)){reg(i,true);q.put=true;continue;}if(pass==1)continue;double best=1e18;int bs=-1,bx=0,by=0,ba=0;int st=100;
   for(int s=0;s<2;s++)for(int aa=0;aa<2;aa++){int a=(q.a+aa*90)%180;if(!(q.mask>>s&1))continue;double o0=aa*300+(s!=q.s?(q.cls?3000:1500):0);for(int x=300+(q.x%st);x<69300;x+=st){if(o0+abs(x-q.x)>=best)continue;for(int y=7600+(q.y%st);y<44700;y+=st){double d=o0+hypot(x-q.x,y-q.y);if(d>=best)continue;if(ok(i,s,x,y,a)){best=d;bs=s;bx=x;by=y;ba=a;}}}}
   if(bs<0){fail++;cerr<<"unplaced "<<q.k<<endl;continue;}q.s=bs;q.x=bx;q.y=by;q.a=ba;reg(i,true);q.put=true;}
  if(fail)return 2;cerr<<"legal "<<total()<<endl;}
 map<pair<int,int>,vector<int>> same;for(int i:mv)same[{p[i].w,p[i].h}].push_back(i);
 double E=total(),E0=E;auto t0=chrono::steady_clock::now();long it=0,acc=0;double T=6;
 while(true){if(it%2000==0){double f=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/secs;if(f>=1)break;T=(resume?1.5:6)*pow(.004,f);}it++;
  int i=mv[rng()%mv.size()];auto&q=p[i];double r=U();
  if(r<.35){auto&g=same[{q.w,q.h}];if(g.size()<2)continue;int j=g[rng()%g.size()];if(i==j)continue;auto&o=p[j];double b=cost(i)+cost(j);if(!(q.mask>>o.s&1)||!(o.mask>>q.s&1))continue;
   if((q.z!=o.z||q.cls!=o.cls)&&(!ok(i,o.s,o.x,o.y,o.a,j)||!ok(j,q.s,q.x,q.y,q.a,i)))continue;
   swap(q.s,o.s);swap(q.x,o.x);swap(q.y,o.y);swap(q.a,o.a);double d=cost(i)+cost(j)-b;
   if(d<=0||U()<exp(-d/T)){swap(q.s,o.s);swap(q.x,o.x);swap(q.y,o.y);swap(q.a,o.a);reg(i,false);reg(j,false);swap(q.s,o.s);swap(q.x,o.x);swap(q.y,o.y);swap(q.a,o.a);reg(i,true);reg(j,true);E+=d;acc++;}
   else{swap(q.s,o.s);swap(q.x,o.x);swap(q.y,o.y);swap(q.a,o.a);}continue;}
  int s=q.s,x=q.x,y=q.y,a=q.a;
  if(r<.80){double k=300*pow(40,U());x+=(int)((U()*2-1)*k);y+=(int)((U()*2-1)*k);if(U()<.15)a=90-a%180;}
  else{if(adj[i].empty())continue;auto&t=l[adj[i][rng()%adj[i].size()]];int X=t.x,Y=t.y,S=t.s;if(t.b>=0){auto&o=p[t.a==i?t.b:t.a];X=o.x;Y=o.y;S=o.s;}double k=1500+3500*U();x=X+(int)((U()*2-1)*k);y=Y+(int)((U()*2-1)*k);if(S>=0&&U()<.6)s=S;else if(U()<.3)s^=1;if(U()<.5)a=90-a%180;}
  x=(x+25)/50*50;y=(y+25)/50*50;if(a<0)a+=180;
  if(!ok(i,s,x,y,a))continue;double b=cost(i);P bak=q;reg(i,false);q.s=s;q.x=x;q.y=y;q.a=a;double d=cost(i)-b;
  if(d<=0||U()<exp(-d/T)){reg(i,true);E+=d;acc++;}else{q=bak;reg(i,true);}
 }
 cerr<<"iter "<<it<<" acc "<<acc<<" cost "<<E0<<" -> "<<total()<<endl;
 for(auto&q:p)if(!q.fix)cout<<q.k<<" "<<q.s<<" "<<q.x<<" "<<q.y<<" "<<q.a<<"\n";
}
