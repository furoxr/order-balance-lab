#include <cstdio>
#include <cmath>
#include <array>
#include <algorithm>
#include <random>
#include <vector>
#include <cassert>
using namespace std;
using Cut=array<double,128>;
using V=array<double,7>;
struct Order{V a;double fixed[5],plan,lim[23];};
int from[23],dest[23];
V initial;
constexpr double tol=1e-5;
void relax(Cut& d){
 for(int b=1;b<128;b*=2)for(int i=0;i<128;i+=2*b)
 for(int j=i;j<i+b;j++)d[j]=min(d[j],d[j+b]);
}
struct Cost{Cut net,in;};
Cost prep(const Order &m){
 Cost p={};
 for(int s=1;s<128;s++){
  int j=__builtin_ctz(s);p.net[s]=p.net[s&(s-1)]+m.a[j];
  for(int e=0;e<23;e++)if(((s>>dest[e])&1)&&!((s>>from[e])&1))p.in[s]+=m.lim[e];
 }
 return p;
}
double step(Cut &d,const Cost& p,double f=1){
 double z=0;
 for(int s=0;s<128;s++){d[s]+=p.net[s]+p.in[s]*f;z=min(z,d[s]);}
 relax(d);return -z;
}
int main(){
 double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 Cut start={};for(int s=0;s<128;s++)for(int j=0;j<7;j++)if((s>>j)&1)start[s]+=h[j];
 for(int i=0;i<23;i++){from[i]=h[7+2*i];dest[i]=h[8+2*i];}
 Order seq[87];puts("id,foreign,nonbank,first,multi");
 for(int id=1;fread(seq,sizeof(Order),87,stdin)==87;id++){
  Cost p[24];int k=0;
  for(int t=0;t<24;t++){p[t]=prep(seq[k]);k+=t<21?4:1;}
  for(auto [f,n]:vector<pair<int,int>>{{0,0},{10,10},{25,25},{35,35},{40,40}}){
   for(int j=0;j<3;j++){
    Order o=seq[j*4];if(f){
     double tot=0;for(int l=0;l<5;l++)tot+=o.lim[l];
     double fill=min(1.,o.plan/tot);
     o.lim[3]*=fill*(1-n*.01);o.lim[4]*=fill*(1-f*.01);
    }p[j]=prep(o);
   }
   int first=0,multi=0;auto d=start;
   for(int t=0;t<24;t++){
    double gap=step(d,p[t]);
    if(gap>tol&&!first)first=t+1;
    if(gap>=100){
     bool ok=false;
     for(int j=0;j<7&&!ok;j++){
      auto a=start;
      for(int s=0;s<128;s++)if((s>>j)&1)a[s]+=1e8;
      for(int r=0;r<=t;r++)if(step(a,p[r])>tol)break;else if(r==t)ok=true;
     }
     if(!ok){multi=t+1;break;}
    }
   }
   printf("%d,%d,%d,%d,%d\n",id,f,n,first,multi);
  }
 }
}
