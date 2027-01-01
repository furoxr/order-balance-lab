#include <array>
#include <cstdio>
#include <algorithm>
#include <cassert>
#include <cmath>
using namespace std;
constexpr double eps=1e-10;
#include <vector>
#include <fstream>
#include <sstream>
#include <string>
const int K=40;
struct HH{int q,thin,high,eq;double w,inc,labor,spend,cash,debt,pay,stock,other,trans;} F[K];
void load(){
 ifstream f("groups.csv");string s;getline(f,s);
 for(auto &x:F){getline(f,s);replace(s.begin(),s.end(),',',' ');istringstream a(s);double n,h,r;
 a>>x.q>>x.thin>>x.high>>x.eq>>x.w>>n>>x.inc>>x.labor>>x.spend>>x.cash>>x.debt>>x.pay>>x.stock>>h>>r>>x.other>>x.trans;assert(a);
 }
 for(auto k:{&HH::inc,&HH::labor,&HH::spend,&HH::cash,&HH::debt,&HH::pay,&HH::stock,&HH::other,&HH::trans}){
  double s=0;for(auto &x:F)s+=x.*k*x.w;
  for(auto &x:F)x.*k=x.*k*x.w/s;
 }
}
struct Order{int i;double p,q;};
struct Market{
 Order b[150],s[150];int nb=0,ns=0;double qty=0,val=0;
 void buy(int i,double p,double q){if(q>eps)b[nb++]={i,p,q};}
 void sell(int i,double p,double q){if(q>eps)s[ns++]={i,p,q};}
 template<class T>double trade(double last,T settle){
  sort(b,b+nb,[](auto x,auto y){return x.p>y.p;});
  sort(s,s+ns,[](auto x,auto y){return x.p<y.p;});
  int i=0,j=0;
  while(i<nb&&j<ns&&b[i].p>=s[j].p){
   auto &x=b[i],&y=s[j];double v=min(x.q,y.q),p=(x.p+y.p)/2;
   assert(x.i!=y.i&&p>0);settle(x.i,y.i,v,p);qty+=v;val+=v*p;
   x.q-=v;y.q-=v;if(x.q<eps)i++;if(y.q<eps)j++;
  }
  return qty>eps?val/qty:last;
 }
};
