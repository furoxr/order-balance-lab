#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <fstream>
#include <sstream>
#include <string>
using namespace std;
constexpr int K=40,J=6,R=5,B=K*J,Y=100;
constexpr double eps=1e-10;
double w[K],inc[K];int quint[K];
// TWh ex computing and robotic power, million acre-years, Mt copper,
// billions of equivalent accelerator hours, billions of robot hours.
double use[J][R]={{560,278,.035,1.2,6},{1550,4,.36,1.6,7},{620,4,.105,5.7,12},{830,33,.62,2.4,14},{160,0,.135,17,3},{500,62,.305,3.8,13}};
double age[J]={8,20,10,12,5,8};
double value[J]={.23,.22,.20,.13,.09,.13};
struct Random{
 uint32_t v;
 double u(){v^=v<<13;v^=v>>17;v^=v<<5;return (v+.5)/4294967296.;}
 double z(){return u()+u()+u()-1.5;}
};
struct Bid{int k;double key;};
struct Summary{double norm=0,basic=0,extra=0,unmet=0,disp=0,waste=0,urgent=0,low=0,top=0,prod=0,num=0;};
struct Stats{double a[40]={};} annual[Y];
struct Economy{
 double cash[K]={},last[J],budget[B],take[B],demand[B],req[B],urg[B],cap[R],left[R],bank=0,rock=47,stock=0,back[130]={};
 int mode,sc;
 double scale=1,rec=.60;
 Economy(int m,int s):mode(m),sc(s){
  if(s==2)scale=1.55;
  if(s==3)rec=.90; if(s==7||s==9)rec=.30;
  for(int i=0;i<K;i++)cash[i]=(m==0||m==4)?(s==5?inc[i]:w[i]):0;
  fill(last,last+J,1.);
  for(int j=0;j<J;j++)for(int t=0;t<age[j];t++)back[t]+=.8*use[j][2];
 }
 void deliver(int k,double v){
  int j=k%J;
  for(int f=0;f<R;f++)if(use[j][f]>0)v=min(v,left[f]/use[j][f]);
  v=max(0.,v);
  take[k]+=v;
  for(int f=0;f<R;f++)left[f]=max(0.,left[f]-v*use[j][f]);
 }
 // Progressive filling: all active orders advance at the same fulfillment rate.
 // Freeze only goods that need an exhausted input.
 void fillTier(int a,int b,bool urgent=false){
  double total[J]={},ratio[J]={};bool live[J]={};
  for(int i=0;i<K;i++)for(int j=a;j<b;j++)total[j]+=req[i*J+j];
  for(int j=a;j<b;j++)live[j]=true;
  for(int round=0;round<=R;round++){
   double delta=1,need[R]={};bool any=false;
   for(int j=a;j<b;j++)if(live[j]){
    for(int f=0;f<R;f++)if(use[j][f]>eps&&left[f]<1e-7)live[j]=false;
    if(!live[j])continue;
    any=true;delta=min(delta,1-ratio[j]);
    for(int f=0;f<R;f++)need[f]+=total[j]*use[j][f];
   }
   if(!any)break;
   for(int f=0;f<R;f++)if(need[f]>eps)delta=min(delta,left[f]/need[f]);
   for(int j=a;j<b;j++)if(live[j]){
    ratio[j]+=delta;
    if(ratio[j]>=1-eps)live[j]=false;
   }
   for(int f=0;f<R;f++)left[f]=max(0.,left[f]-need[f]*delta);
  }
  for(int i=0;i<K;i++)for(int j=a;j<b;j++)take[i*J+j]=req[i*J+j]*ratio[j];
 }
 void priced(int a){
  // Sealed, pay-as-bid orders. Each group reserves its own budget before matching.
  double cost[J]={},supply[J]={},sold[J]={},pot=0;
  double denom=a==3?.35:1.;
  for(int i=0;i<K;i++){
   if(mode==0||mode==4)cash[i]+=w[i]*bank;else cash[i]=(mode==1?cash[i]:0)+w[i];
   pot+=cash[i];
  }
  bank=0;
  for(int j=a;j<J;j++){
   for(int f=0;f<R;f++)cost[j]+=use[j][f]/max(1e-7,cap[f]);
   cost[j]=max(eps,cost[j])*(.7+.3*last[j]);
  }
  Bid bids[B];int n=0;
  for(int i=0;i<K;i++){
   double sum=0;
   for(int j=a;j<J;j++){
    int k=i*J+j;budget[k]=req[k]*urg[k]*value[j]*(j<3?1.65:1.)*(sc==6&&j<3?2.:1.);
    sum+=budget[k];
   }
   double spend=cash[i];
   if(mode!=2)spend=min(spend,w[i]*pot*(.85+.3*min(2.,sum/(w[i]*denom))));
   for(int j=a;j<J;j++){
    int k=i*J+j;budget[k]*=spend/sum;
    bids[n++]={k,budget[k]/(cost[j]*req[k])};supply[j]+=req[k];
   }
  }
  sort(bids,bids+n,[](Bid x,Bid y){return x.key>y.key;});
  for(int z=0;z<n;z++){
   int k=bids[z].k;deliver(k,req[k]);int j=k%J;
   double p=budget[k]*take[k]/req[k];cash[k/J]-=p;bank+=p;sold[j]+=take[k];
  }
  double remain=bank;
  for(double c:cash){assert(c>-1e-8);remain+=c;}
  assert(abs(remain-pot)<1e-7);
  if(mode==0||mode==4)assert(abs(remain-1)<1e-7);
  for(int j=a;j<J;j++)last[j]=.7*last[j]+.3*(sold[j]/supply[j]);
 }
 void run(int id){
  Random rng{uint32_t(id*712391u+2026)};double cycle[R]={},bias[K],cuStart=0,scrap=0,totalUse=0;
  for(double &x:bias)x=rng.z();
  double avg[18]={};int exhausted=0,crisis=0,streak=0;
  for(int t=0;t<Y;t++){
   for(int f=0;f<R;f++)cycle[f]=.55*cycle[f]+rng.z();
   double shock=rng.u()<.06?.78:1.;
   cap[0]=4425*.92*scale*clamp(.96+.11*cycle[0],.63,1.)*shock;
   cap[1]=377*.90*clamp(.96+.13*cycle[1],.55,1.);
   cap[2]=min(sc==9?rock/(100-t):rock,clamp(.94+.13*cycle[2],.55,1.))+stock+rec*back[t];
   cap[3]=26*scale*clamp(.95+.14*cycle[3],.55,1.)*shock;
   cap[4]=47.244*scale*clamp(.96+.13*cycle[4],.55,1.)*shock;
   if(sc==4){cap[3]/=40;cap[4]/=20;}
   copy(cap,cap+R,left);double common=rng.z();
   fill(take,take+B,0.);
   for(int i=0;i<K;i++)for(int j=0;j<J;j++){
    int k=i*J+j;
    double u=rng.z(),spike=(rng.u()<.045?1.:0.);
    demand[k]=w[i]*clamp(1.+.09*common+.12*bias[i]+(j<3?.21:.4)*u+spike*(j<3?.36:1.1),.25,2.6);
    urg[k]=clamp(1.+.27*u+.65*spike+.12*rng.z(),.5,2.2);
    double extra=(.1+.4*rng.u());
    bool free=mode==3||mode==5||(mode==4&&j<3);
    req[k]=demand[k]*((sc==1&&free)||sc==8?1+extra:1);
   }
   if(mode<=2)priced(0);
   else if(mode==3){
    Random queueR{uint32_t(id*556677u+17713u*t+311u)};int order[B];for(int k=0;k<B;k++)order[k]=k;
    for(int k=B-1;k>0;k--)swap(order[k],order[int(queueR.u()*(k+1))]);
    for(int k:order)deliver(k,req[k]);
   }else if(sc==10&&mode==5){
    // Direct priority declarations: 80% of basic requests first, then relative urgency.
    for(int i=0;i<K;i++)for(int j=0;j<3;j++)req[i*J+j]*=.8;
    fillTier(0,3);
    Bid queue[B];for(int k=0;k<B;k++){if(k%J<3)req[k]/=.8;queue[k]={k,urg[k]+(k%J<3?3.:0.)};}
    sort(queue,queue+B,[](Bid x,Bid y){return x.key>y.key;});
    for(auto item:queue){int k=item.k;deliver(k,req[k]-take[k]);}
   }else {fillTier(0,3);if(mode==4)priced(3);else fillTier(3,6);}
   double units[J]={},satisfied[J]={},needs[J]={},used[R]={};
   double realized=0,goal=0,basic=0,ess=0,urgent=0,bad=0,low=0,top=0,missing=0,allocated=0,unmet=0;
   for(int i=0;i<K;i++){
    double b=0,all=0;
    for(int j=0;j<J;j++){
     int k=i*J+j;double x=min(take[k],demand[k]),v=value[j];
     units[j]+=take[k];satisfied[j]+=x;needs[j]+=demand[k];
     realized+=v*x;allocated+=v*take[k];goal+=v*demand[k];
     urgent+=v*x*urg[k];unmet+=v*demand[k]*urg[k];
     all+=v*x/demand[k];
     if(j<3){ess+=v*demand[k];basic+=v*x;b+=v*x/demand[k]/.65;}
    }
    bad+=w[i]*(b<.80);missing+=w[i]*(1-b)*(1-b);
    if(quint[i]<=2)low+=all*w[i]/.4;
    if(quint[i]==5)top+=all*w[i]/.2;
   }
   for(int j=0;j<J;j++){
    back[t+int(age[j])]+=units[j]*use[j][2];
    for(int f=0;f<R;f++)used[f]+=units[j]*use[j][f];
   }
   for(int f=0;f<R;f++)assert(abs(used[f]+left[f]-cap[f])<1e-5&&used[f]<=cap[f]+1e-5);
   double recycled=stock+rec*back[t],mine=max(0.,used[2]-recycled);
   stock=max(0.,recycled-used[2]);rock=max(0.,rock-mine);
   totalUse+=used[2];scrap+=rec*back[t];
   assert(rock>=-1e-8&&abs(47+scrap-rock-stock-totalUse)<1e-6);
   if(rock<1e-7&&!exhausted)exhausted=t+1;
   streak=basic/ess<.9?streak+1:0;if(streak>=3&&!crisis)crisis=t+1;
   double r[]={realized/goal,basic/ess,(realized-basic)/(goal-ess),bad,urgent/unmet,allocated>eps?max(0.,1-realized/allocated):0,low,top,rock,mine,used[0]/cap[0],used[1]/cap[1],cap[2]>eps?used[2]/cap[2]:0,used[3]/cap[3],used[4]/cap[4],sqrt(missing),t>=90?realized/goal:0,t>=90?basic/ess:0};
   for(int j=0;j<18;j++){avg[j]+=r[j]/(j>=16?10:100);annual[t].a[j]+=r[j];}
   for(int j=0;j<J;j++)annual[t].a[18+j]+=satisfied[j]/needs[j];
   for(int f=0;f<R;f++)annual[t].a[24+f]+=left[f]<1e-6;
  }
  printf("%d,%d,%d,%d,%d",id,sc,mode,exhausted,crisis);for(double v:avg)printf(",%.7f",v);puts("");
 }
};
int main(int argc,char**argv){
 ifstream in("groups.csv");string line;getline(in,line);double total=0;
 for(int i=0;i<K;i++){getline(in,line);replace(line.begin(),line.end(),',',' ');istringstream f(line);double x;f>>quint[i]>>x>>x>>x>>w[i]>>x>>x>>x>>x>>inc[i];inc[i]*=w[i];total+=inc[i];}
 for(auto &x:inc)x/=total;
 for(int j=0;j<J;j++)use[j][0]+=.91*use[j][3]+3*use[j][4];
 int sc=atoi(argv[1]),mode=atoi(argv[2]),n=atoi(argv[3]);
 for(int i=1;i<=n;i++){Economy e(mode,sc);e.run(i);}
 for(int t=0;t<Y;t++){
  fprintf(stderr,"%d,%d,%d",sc,mode,t+1);for(int j=0;j<29;j++)fprintf(stderr,",%.8f",annual[t].a[j]/n);fprintf(stderr,"\n");
 }
}
