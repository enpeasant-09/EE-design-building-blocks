// simulated-annealing placement. stdin: seed iters gap n ; per part: fixed x y rot npads {bbox per 4 rots: x0 y0 x1 y1} {pads: net px py (rot 0)} ; nets: m {weight side(0,1=L,2=R)} ; pairs: k {pa padidx pb padidx w} ; keepouts: q {x0 y0 x1 y1}
#include <bits/stdc++.h>
using namespace std; typedef double D;
struct Pad{int net;D x,y;}; struct Part{int fix;D x,y;int r;vector<Pad>p;D b[4][4];};
int n,m;vector<Part>P;vector<D>W;vector<int>side;struct Pr{int a,i,b,j;D w;};vector<Pr>pr;vector<array<D,4>>K;D gap,aspect;
static inline void pos(const Part&a,int i,D&x,D&y){D px=a.p[i].x,py=a.p[i].y;switch(a.r){case 0:x=px;y=py;break;case 1:x=py;y=-px;break;case 2:x=-px;y=-py;break;default:x=-py;y=px;}x+=a.x;y+=a.y;}
D cost(D pen,int*nx=0,D*ov=0){
  static vector<vector<pair<D,D>>>N;N.assign(m,{});D x0=1e9,y0=1e9,x1=-1e9,y1=-1e9,c=0,o=0;
  for(auto&a:P){for(size_t i=0;i<a.p.size();i++)if(a.p[i].net>=0){D x,y;pos(a,i,x,y);N[a.p[i].net].push_back({x,y});}
    x0=min(x0,a.x+a.b[a.r][0]);y0=min(y0,a.y+a.b[a.r][1]);x1=max(x1,a.x+a.b[a.r][2]);y1=max(y1,a.y+a.b[a.r][3]);}
  for(int i=0;i<n;i++){auto&a=P[i];for(int j=i+1;j<n;j++){auto&b=P[j];D dx=min(a.x+a.b[a.r][2],b.x+b.b[b.r][2])-max(a.x+a.b[a.r][0],b.x+b.b[b.r][0])+gap,dy=min(a.y+a.b[a.r][3],b.y+b.b[b.r][3])-max(a.y+a.b[a.r][1],b.y+b.b[b.r][1])+gap;if(dx>1e-6&&dy>1e-6)o+=min(dx,dy)+.3;}
    if(!a.fix)for(auto&k:K){D dx=min(a.x+a.b[a.r][2],k[2])-max(a.x+a.b[a.r][0],k[0]),dy=min(a.y+a.b[a.r][3],k[3])-max(a.y+a.b[a.r][1],k[1]);if(dx>1e-6&&dy>1e-6)o+=min(dx,dy)+.3;}}
  struct E{D ax,ay,bx,by;int n;};static vector<E>e;e.clear();
  for(int t=0;t<m;t++){auto&v=N[t];int k=v.size();if(!k)continue;vector<D>d(k,1e9);vector<int>f(k,0);vector<char>u(k,0);u[0]=1;for(int i=1;i<k;i++)d[i]=hypot(v[i].first-v[0].first,v[i].second-v[0].second);
    for(int q=1;q<k;q++){int b=-1;for(int i=0;i<k;i++)if(!u[i]&&(b<0||d[i]<d[b]))b=i;u[b]=1;c+=W[t]*d[b];e.push_back({v[b].first,v[b].second,v[f[b]].first,v[f[b]].second,t});for(int i=0;i<k;i++)if(!u[i]){D z=hypot(v[i].first-v[b].first,v[i].second-v[b].second);if(z<d[i]){d[i]=z;f[i]=b;}}}
    if(side[t]){D g=1e9;int bi=0;for(int i=0;i<k;i++){D z=side[t]==1?v[i].first-x0:x1-v[i].first;if(z<g){g=z;bi=i;}}c+=.9*g;e.push_back({v[bi].first,v[bi].second,side[t]==1?x0-1:x1+1,v[bi].second,t});}}
  int X=0;auto cr=[](D ax,D ay,D bx,D by,D cx,D cy){return (bx-ax)*(cy-ay)-(by-ay)*(cx-ax);};
  for(size_t i=0;i<e.size();i++)for(size_t j=i+1;j<e.size();j++){auto&a=e[i],&b=e[j];if(a.n==b.n)continue;if(max(a.ax,a.bx)<min(b.ax,b.bx)||max(b.ax,b.bx)<min(a.ax,a.bx)||max(a.ay,a.by)<min(b.ay,b.by)||max(b.ay,b.by)<min(a.ay,a.by))continue;
    if((cr(a.ax,a.ay,a.bx,a.by,b.ax,b.ay)>0)!=(cr(a.ax,a.ay,a.bx,a.by,b.bx,b.by)>0)&&(cr(b.ax,b.ay,b.bx,b.by,a.ax,a.ay)>0)!=(cr(b.ax,b.ay,b.bx,b.by,a.bx,a.by)>0))X++;}
  for(auto&q:pr){D ax,ay,bx,by;pos(P[q.a],q.i,ax,ay);pos(P[q.b],q.j,bx,by);c+=q.w*hypot(ax-bx,ay-by);}
  D al=0;for(int i=0;i<n;i++)if(P[i].p.size()<=3){D b=1;for(int j=0;j<n;j++)if(j!=i&&P[j].p.size()<=3){D dx=fabs(P[i].x-P[j].x),dy=fabs(P[i].y-P[j].y);if((dx<.01&&dy<4)||(dy<.01&&dx<4)){b=0;break;}}al+=b;}
  D w=x1-x0,h=y1-y0;c+=X*4.0+.06*w*h+.5*max(0.0,h-w*aspect)+al*.8;if(nx)*nx=X;if(ov)*ov=o;return c+pen*o;}
int main(){unsigned seed;long it;cin>>seed>>it>>gap>>aspect>>n;P.resize(n);for(auto&a:P){int k;cin>>a.fix>>a.x>>a.y>>a.r>>k;for(auto&b:a.b)for(auto&z:b)cin>>z;a.p.resize(k);for(auto&p:a.p)cin>>p.net>>p.x>>p.y;}
  cin>>m;W.resize(m);side.resize(m);for(int i=0;i<m;i++)cin>>W[i]>>side[i];int k;cin>>k;pr.resize(k);for(auto&q:pr)cin>>q.a>>q.i>>q.b>>q.j>>q.w;cin>>k;K.resize(k);for(auto&q:K)for(auto&z:q)cin>>z;
  mt19937 g(seed);auto U=[&]{return g()/4294967296.0;};const D S=.25;
  for(auto&a:P)if(!a.fix){a.x=round((U()*20)/S)*S;a.y=round((U()*14-7)/S)*S;a.r=g()%4;}
  vector<int>mv;for(int i=0;i<n;i++)if(!P[i].fix)mv.push_back(i);
  D c=cost(1);vector<Part>best=P;D bc=1e18;for(long t=0;t<it;t++){D f=(D)t/it,T=12*pow(.012,f)*(f>.97?.1:1),pen=1+30*f*f,R=max(.25,12*pow(1-f,1.5));if(t%2000==0)c=cost(pen);
    int i=mv[g()%mv.size()],j=-1;Part a=P[i],b;D u=U();
    if(u<.62){P[i].x+=round((U()*2-1)*R/S)*S;P[i].y+=round((U()*2-1)*R/S)*S;}else if(u<.75)P[i].r=g()%4;else if(u<.88){j=mv[g()%mv.size()];if(j==i)continue;b=P[j];swap(P[i].x,P[j].x);swap(P[i].y,P[j].y);}
    else{int q=g()%n;if(q==i)continue;if(U()<.5)P[i].x=P[q].x;else P[i].y=P[q].y;}
    D z=cost(pen);if(z<=c||U()<exp((c-z)/T)){c=z;if(f>.9){D o;int x;cost(pen,&x,&o);if(o<1e-6&&c<bc){bc=c;best=P;}}}else{if(j>=0)P[j]=b;P[i]=a;}}
  P=best;int X;D o;cost(1,&X,&o);printf("%g %d %g\n",bc,X,o);for(auto&a:P)printf("%g %g %d\n",a.x,a.y,a.r*90);}
