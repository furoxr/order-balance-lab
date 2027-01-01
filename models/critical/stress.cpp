#define main ignored_entry
#include "critical.cpp"
#undef main
int main(){
 double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 Cut start={};for(int s=0;s<128;s++)for(int j=0;j<7;j++)if((s>>j)&1)start[s]+=h[j];
 for(int i=0;i<23;i++){from[i]=h[7+2*i];dest[i]=h[8+2*i];}
 Order seq[87];puts("id,foreign,nonbank,first,multi");
 for(int id=1;fread(seq,sizeof(Order),87,stdin)==87;id++){
  Cost p[24];int k=0;
  for(int t=0;t<24;t++){p[t]=prep(seq[k]);k+=t<21?4:1;}
  for(auto [f,n]:vector<pair<int,int>>{{0,0},{25,0},{25,25},{40,40}}){
   for(int j=0;j<3;j++){
    Order o=seq[j*4];o.lim[3]*=1-n*.01;o.lim[4]*=1-f*.01;p[j]=prep(o);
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
