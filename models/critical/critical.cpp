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
void suffix(Cut& a){
 for(int b=1;b<128;b*=2)for(int i=0;i<128;i+=2*b)
 for(int j=i;j<i+b;j++)a[j+b]=min(a[j+b],a[j]);
}
bool cross(int s,int e){return ((s>>dest[e])&1)&&!((s>>from[e])&1);}
void measure(int id,int t,const Cut &d,const Order *m,bool detail){
 Cost p[3]={prep(m[0]),prep(m[1]),prep(m[2])};
 int fail=predicted(d,p,1);
 if(fail){printf("%d,%d,%d,0,0,0,0,0,0,0,0,0,0,0,0,0\n",id,t,fail);return;}
 Cut f[3],r[4]={};
 for(int k=0;k<3;k++){
  f[k]=k?f[k-1]:d;if(k)relax(f[k]);
  for(int s=0;s<128;s++)f[k][s]+=p[k].net[s]+p[k].in[s];
 }
 for(int k=2;k>=0;k--){
  for(int s=0;s<128;s++)r[k][s]=r[k+1][s]+p[k].net[s]+p[k].in[s];
  suffix(r[k]);
 }
 double req[3][23],mandatory=0,cap=0,lsq=0,top=0,worst=0,maxGap=0;
 int size=0,links=0;V suppliers={};
 for(int k=0;k<3;k++)for(int e=0;e<23;e++){
  double slack=1e30,v=m[k].lim[e];cap+=v;
  for(int s=0;s<128;s++)if(cross(s,e))slack=min(slack,f[k][s]+r[k+1][s]);
  double g=max(0.,v-slack);if(g<tol)g=0;
  req[k][e]=g;mandatory+=g;suppliers[from[e]]+=g;lsq+=g*g;
  top=max(top,g/v);size+=g>0;
 }
 double sumLoss=0,sumSq=0;double conc=0;if(mandatory>tol)for(double x:suppliers)conc+=pow(x/mandatory,2);
 int key=-1;
 for(int e=0;e<23;e++){
  auto x=d;double den=0;
  for(int k=0;k<3;k++){
   den+=m[k].lim[e];
   for(int s=0;s<128;s++)x[s]+=p[k].net[s]+p[k].in[s]-(cross(s,e)?m[k].lim[e]:0.);
   relax(x);
  }
  double loss=max(0.,-x[0]);if(loss<tol)loss=0;
  if(loss>maxGap){maxGap=loss;key=e;}
  sumLoss+=loss;sumSq+=loss*loss;links+=loss>0;worst=max(worst,loss/den);
  if(detail)for(int k=0;k<3;k++)fprintf(stderr,"%d,%d,%d,%d,%d,%.8f,%.8f,%.8f\n",id,t,k+1,from[e],dest[e],m[k].lim[e],req[k][e],loss);
 }
 printf("%d,%d,0,%d,%.6f,%.6f,%.7f,%.7f,%.7f,%d,%.7f,%.6f,%d,%.7f,%.7f,%.6f\n",id,t,size,mandatory,cap,conc,top,mandatory/cap,links,worst,maxGap,key,mandatory>tol?lsq/(mandatory*mandatory):0,sumLoss>tol?sumSq/(sumLoss*sumLoss):0,sumLoss);
}
int main(int argc,char**argv){
 static_assert(sizeof(Order)==30*8);
 double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 Cut start={};
 for(int s=0;s<128;s++)for(int j=0;j<7;j++)if((s>>j)&1)start[s]+=h[j];
 for(int i=0;i<23;i++){from[i]=h[7+2*i];dest[i]=h[8+2*i];}
 Order seq[87];
 puts("id,t,fail,count,min_bn,limit_bn,hhi,peak,share,links,lossRatio,loss_bn,key,orderHHI,channelHHI,totalExposure");
 for(int id=argc>1?atoi(argv[1]):0;fread(seq,sizeof(Order),87,stdin)==87;id++){
  if(!id){measure(0,0,start,seq,true);if(argc>2)break;}
  auto d=start;int k=0;
  for(int t=1;t<=24;t++){
   if(step(d,prep(seq[k++]))>tol){printf("%d,%d,-1,0,0,0,0,0,0,0,0,0,0,0,0,0\n",id,t);break;}
   if(t<=21){measure(id,t,d,seq+k,id==5055||id==6143||id==9961);k+=3;}
  }
 }
 return 0;
}
