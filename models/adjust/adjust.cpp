#include <cstdio>
#include <algorithm>
#include <array>
#include <cmath>
#include <cassert>
#include <cstdlib>
#include <cstring>
using namespace std;
const double eps=1e-7,inf=1e7;
struct Order{double a[7],fixed[5],plan,lim[23];};
int src[28],dst[28];double init[7],scale=1;
struct Book{
 int head[175],to[3600],nx[3600],w[3600],n,idx[24][23];double c[3600];
 void reset(){n=0;fill(head,head+175,-1);}
 void arc(int i,int j,double x){to[n]=j;nx[n]=head[i];head[i]=n;c[n++]=x;}
 void add(int i,int j,double x,int price=0){arc(i,j,x);arc(j,i,0);w[n-2]=price;w[n-1]=-price;}
 bool append(int t,const Order &m){
  int k=2+7*t;double b[7],tot=0;
  for(int j=0;j<5;j++)tot+=m.lim[j];
  for(int i=0;i<7;i++){
   b[i]=m.a[i]+(t?0:init[i]);if(t)add(k+i-7,k+i,inf);
  }
  for(int j=0;j<23;j++){
   int i=src[j],l=dst[j];
   double v=j<5?min(1.,scale*m.plan/tot)*m.lim[j]:0;
   b[i]-=v;b[l]+=v;idx[t][j]=n;add(k+i,k+l,m.lim[j]-v,1);add(k+l,k+i,v,1);
  }
  double need=0;
  for(int i=0;i<7;i++)if(b[i]>0)add(0,k+i,b[i]);else{add(k+i,1,-b[i]);need-=b[i];}
  int prev[175],q[256],dist[175];
  while(need>eps){
   fill(prev,prev+175,-1);prev[0]=-2;q[0]=0;int end=1;
   fill(dist,dist+175,9999);dist[0]=0;bool used[175]={};
   for(int j=0;j<end;j++){
    int i=q[j%256];used[i]=false;if(i==1)continue;
    for(int e=head[i];e>=0;e=nx[e]){
     int b=to[e];if(b&&c[e]>eps&&dist[i]+w[e]<dist[b]){
      dist[b]=dist[i]+w[e];prev[b]=e;if(!used[b]){q[end++%256]=b;used[b]=true;}
     }
    }
   }
   if(prev[1]<0)return false;
   double v=inf;
   for(int i=1;i!=0;i=to[prev[i]^1])v=min(v,c[prev[i]]);
   for(int i=1;i!=0;i=to[prev[i]^1]){c[prev[i]]-=v;c[prev[i]^1]+=v;}
   need-=v;
  }
  return true;
 }
}hist,base;
// Residual rerouting of a removed payment: forward cash carry and reduction
// of planned cash carry are free, each changed financing edge costs one.
struct Net{
 int head[22],to[700],nx[700],w[700],n,ord[700];double v[700];
 void reset(){n=0;fill(head,head+22,-1);}
 void arc(int i,int j,int cost,double x,int id){to[n]=j;nx[n]=head[i];head[i]=n;w[n]=cost;v[n]=x;ord[n++]=id;}
 void add(int i,int j,int cost,double x,int id=-1){if(x>eps){arc(i,j,cost,x,id);arc(j,i,-cost,0,id);}}
}net;
struct Stats{
 double vol=0,paid[3]={},lost[3]={},peak[3]={},mass[3]={};int num=0;
 void put(double size,int k,double cost){
  if(cost<0)lost[k]+=size;
  else {paid[k]+=size*cost;mass[k]+=size;peak[k]=max(peak[k],cost);}
 }
};
FILE *detail;
void measure(int id,int t,const Order *seq,bool log){
 double cash[7],amt[84]={};copy(init,init+7,cash);net.reset();
 for(int j=0;j<t+3;j++){
  int k=j-t;
  for(int i=0;i<7;i++)cash[i]+=seq[j].a[i];
  for(int e=0;e<23;e++){
   int u=src[e],l=dst[e];int z=base.idx[j][e];double x=base.c[z+2]+base.c[z+1];
   cash[u]-=x;cash[l]+=x;
   if(k>=0){
    int key=28*k+e;amt[key]=x;
    net.add(7*k+u,7*k+l,1,seq[j].lim[e]-x,key);
    net.add(7*k+l,7*k+u,1,x,key);
   }
  }
  for(int i=0;i<7;i++){
   assert(cash[i]>-1e-5);
   if(k>=0){int a=7*k+i,b=k==2?21:a+7;net.add(a,b,0,inf);net.add(b,a,0,cash[i]);}
  }
  if(k>=0)for(int e=0;e<5;e++)amt[28*k+23+e]=seq[j].fixed[e];
 }
 Stats st;
 for(int h=0;h<84;h++)if(amt[h]>eps){
  int e=h%28,k=h/28,source=7*k+src[e],target=7*k+dst[e];
  double cap[700];memcpy(cap,net.v,net.n*sizeof(double));
  double size=amt[h],got=0,work=0,ans[]={-1.,-1.,-1.};
  while(got<size-eps){
   int dist[22],q[64],prev[22];bool in[22]={};
   fill(dist,dist+22,999);dist[source]=0;q[0]=source;int end=1;
   for(int a=0;a<end;a++){
    int i=q[a%64];in[i]=false;
    for(int l=net.head[i];l>=0;l=net.nx[l])if(cap[l]>eps&&net.ord[l]!=h){
     int b=net.to[l],p=dist[i]+net.w[l];if(p>=dist[b])continue;
     dist[b]=p;prev[b]=l;
     if(!in[b]){in[b]=true;q[end++%64]=b;}
    }
   }
   if(dist[target]==999)break;
   double x=size-got;
   for(int b=target;b!=source;b=net.to[prev[b]^1])x=min(x,cap[prev[b]]);
   for(int b=target;b!=source;b=net.to[prev[b]^1]){cap[prev[b]]-=x;cap[prev[b]^1]+=x;}
   int price=dist[target];assert(price>=0);
   if(got==0)ans[0]=price;
   if(ans[1]<0&&got+x>=.1*size-eps)ans[1]=(work+(.1*size-got)*price)/(.1*size);
   work+=x*price;got+=x;
  }
  if(got>=size-eps)ans[2]=work/size;
  {
   st.vol+=size;st.num++;
   for(int j=0;j<3;j++)st.put(size,j,ans[j]);
  }
  if(log)fprintf(detail,"%d,%d,%d,%d,%d,%d,%.8f,%.7f,%.7f,%.7f,%.8f\n",id,t,k+1,e,src[e],dst[e],size,ans[0],ans[1],ans[2],got/size);
 }
 printf("%d,%d,0",id,t);
 {auto &s=st;printf(",%d,%.6f",s.num,s.vol);
  for(int j=0;j<3;j++)printf(",%.8f,%.8f,%.6f",s.mass[j]?s.paid[j]/s.mass[j]:-1,s.lost[j]/s.vol,s.peak[j]);
 }
 puts("");
}
int main(int argc,char**argv){
 static_assert(sizeof(Order)==36*8);
 double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 copy(h,h+7,init);
 for(int i=0;i<23;i++){src[i]=h[7+2*i];dst[i]=h[8+2*i];}
 int u[]={0,3,2,2,1},v[]={2,2,6,1,2};copy(u,u+5,src+23);copy(v,v+5,dst+23);
 scale=atof(argv[2]);detail=stderr;
 Order seq[87],a[24];
 for(int id=atoi(argv[1]);fread(seq,sizeof(Order),87,stdin)==87;id++){
  hist.reset();int pos=0;
  for(int t=0;t<=24;t++){
   if(t){
    a[t-1]=seq[pos++];
    if(!hist.append(t-1,a[t-1])){printf("%d,%d,-1\n",id,t);break;}
   }
   if(t<=21&&(t||!id)){
    base=hist;int fail=0;
    for(int j=0;j<3;j++){a[t+j]=seq[pos+j];if(!base.append(t+j,a[t+j])){fail=j+1;break;}}
    if(fail)printf("%d,%d,%d\n",id,t,fail);
    else measure(id,t,a,id==0||id==6143||id==5055||id==9961);
    if(argc>3)return 0;
   }
   if(t&&t<=21)pos+=3;
  }
 }
}
