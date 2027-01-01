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
struct Order{V a;double lim[23];};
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
int predicted(Cut d,Cost *p,double f){
 for(int k=0;k<3;k++)if(step(d,p[k],f)>tol)return k+1;
 return 0;
}
vector<array<double,69>> plans;
void design(int n){
 mt19937 r(40591);
 plans.resize(n);
 for(auto &v:plans)for(auto &x:v)x=(r()+.5)/4294967296.;
}
void measure(int id,int t,const Cut &d,const Order *m){
 Cost p[3]={prep(m[0]),prep(m[1]),prep(m[2])};
 int fail=predicted(d,p,1);double lo=0,hi=1;
 if(!fail)for(int i=0;i<11;i++){
  double x=(lo+hi)/2;
  if(predicted(d,p,1-x))hi=x;else lo=x;
 }
 int hit=0,half=0;
 if(!fail){
  V cap={};for(int i=0;i<7;i++)cap[i]=d[1<<i];
  // Ignore a cut only if the sum of its singleton limits implies it.
  int tests[128],num=0;double sum[128]={};
  for(int s=1;s<128;s++){
   sum[s]=sum[s&(s-1)]+cap[__builtin_ctz(s)];
   if(sum[s]>d[s]+1e-7)tests[num++]=s;
  }
  int pos=0;
  for(auto &v:plans){
   V a={},need={};bool ok=true;int l=0;
   for(int j=0;j<3&&ok;j++){
    for(int i=0;i<7;i++)a[i]+=m[j].a[i];
    for(int e=0;e<23;e++){
     double x=m[j].lim[e]*v[l++];a[from[e]]-=x;a[dest[e]]+=x;
    }
    for(int i=0;i<7;i++){need[i]=max(need[i],-a[i]);if(need[i]>cap[i]+tol)ok=false;}
   }
   for(int k=0;k<num&&ok;k++){
    int s=tests[k];double val=0;for(int b=s;b;b&=b-1)val+=need[__builtin_ctz(b)];
    if(val>d[s]+tol)ok=false;
   }
   hit+=ok;half+=ok&&pos<int(plans.size()/2);pos++;
  }
 }
 printf("%d,%d,%d,%d,%d,%.7f,%d\n",id,t,hit,half,(int)plans.size(),lo,fail);
}
int main(int argc,char**argv){
 static_assert(sizeof(Order)==30*8);
 design(argc>1?atoi(argv[1]):512);
 double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 Cut start={};
 for(int s=0;s<128;s++)for(int j=0;j<7;j++)if((s>>j)&1)start[s]+=h[j];
 for(int i=0;i<23;i++){from[i]=h[7+2*i];dest[i]=h[8+2*i];}
 Order seq[87];
 puts("id,t,hits,half,n,buffer,fail");
 for(int id=argc>2?atoi(argv[2]):0;fread(seq,sizeof(Order),87,stdin)==87;id++){
  if(!id){measure(0,0,start,seq);if(argc>3){for(auto &v:plans)for(auto &x:v)x=.8+.2*x;measure(0,0,start,seq);break;}}
  auto d=start;int k=0;
  for(int t=1;t<=24;t++){
   if(step(d,prep(seq[k++]))>tol){printf("%d,%d,-1,-1,0,0,-1\n",id,t);break;}
   if(t<=21){measure(id,t,d,seq+k);k+=3;}
  }
 }
}
