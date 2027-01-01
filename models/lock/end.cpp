#define main original_entry
#include "lock.cpp"
#undef main
double low(const Cut& x){return *min_element(x.begin()+1,x.end());}
Cut extend(Cut last,const Cut&cur){relax(last);for(int s=0;s<128;s++)last[s]+=cur[s];return last;}
Cut fullEnd(int t,const Cut *future,bool replay){
 Cut x={};double powers[25]={1};for(int i=1;i<25;i++)powers[i]=powers[i-1]*.82;
 for(int j=23;j>t;j--){
  if(replay){x=extend(x,future[j]);continue;}
  auto m=base[j];double decay=powers[j-t];
  for(int l=0;l<18;l++)m.fixed[l]*=1+decay*(actual[t].fixed[l]/base[t].fixed[l]-1);
  for(int e=0;e<23;e++)m.m.cap[e]*=1+decay*(actual[t].m.cap[e]/base[t].m.cap[e]-1);
  x=extend(x,get(m));
 }
 return extend(x,cost(book[t].net,actual[t].m.cap));
}
int main(){
 FILE* verify=fopen("verification.csv","w");
 double hdr[90];if(fread(hdr,8,90,stdin)!=90)return 1;
 copy(hdr,hdr+7,initial.begin());
 for(int i=0;i<23;i++){lender[i]=hdr[7+2*i];borrower[i]=hdr[8+2*i];}
 for(int i=0;i<18;i++){fx[i]=hdr[54+2*i];fy[i]=hdr[55+2*i];}
 setup();if(fread(base,sizeof(Record),48,stdin)!=48)return 1;
 puts("id,first,system,kind,lockmonth,edge,serial,before,after,amount,forecastAtLock,signalOpen,signalFill,signalExpiry");
 for(int id=1;fread(actual,sizeof(Record),48,stdin)==48;id++){
  Month seq[24];Cut costs[24];for(int t=0;t<24;t++){seq[t]=actual[t].m;costs[t]=get(actual[t]);}
  auto l=simulate(id,seq,10,.55,.35,.30,0);
  int kind=0,when=0,eid=-1,num=0,open=0,trade=0,exp=0,ok=0;
  double before=0,after=0,amount=0;
  for(int t=0;t<(l.first?l.first:24);t++){
   auto y=fullEnd(t,costs,true),p=fullEnd(t,costs,false);
   double a=low(y),q=low(p),left[23];copy(actual[t].m.cap,actual[t].m.cap+23,left);
   if(!kind&&a< -eps){assert(t==0);kind=1;after=a;}
   bool clean=l.first==0||t+1<l.first;
   if(!open&&q< -eps&&clean)open=t+1;
   V balances=book[t].net;for(int i=0;i<book[t].n;i++){
    auto [r,e,v,rate]=book[t].trades[i];left[e]-=v;
    double b=a,z=q;
    for(int s:crossing[e]){y[s]-=v;p[s]-=v;b=min(b,y[s]);z=min(z,p[s]);}
    bool alarm=q>=-eps&&z< -eps;
    if(alarm&&clean&&!trade)trade=t+1;
    if(!kind&&b< -eps){kind=2;when=t+1;eid=e;num=i+1;amount=v;before=a;after=b;ok=alarm;}
    if(kind==2&&when==t+1&&num==i+1){
      fprintf(verify,"%d,%d,%d,%.12f",id,t+1,e,v);
      for(double w:balances)fprintf(verify,",%.12f",w);
      for(int k=0;k<23;k++)fprintf(verify,",%.12f",left[k]+(k==e?v:0));
      for(int k=t+1;k<24;k++){
       V net={};for(int l=0;l<18;l++){net[fx[l]]-=actual[k].fixed[l];net[fy[l]]+=actual[k].fixed[l];}
       for(double w:net)fprintf(verify,",%.12f",w);
       for(double w:actual[k].m.cap)fprintf(verify,",%.12f",w);
      }
      fprintf(verify,"\n");
    }
    balances[lender[e]]-=v;balances[borrower[e]]+=v;
    a=b;q=z;
   }
   for(int e=0;e<23;e++)for(int s:crossing[e]){
    // Incoming capacity to a cut disappears. Reverse using complement of outgoing subsets.
    y[127-s]-=left[e];p[127-s]-=left[e];
   }
   if(!exp&&q>=-eps&&low(p)<-eps&&clean)exp=t+1;
   if(!kind&&low(y)<-eps){kind=3;when=t+1;before=a;after=low(y);ok=q>=-eps&&low(p)<-eps;}
  }
  assert(bool(kind)==bool(l.first));
  printf("%d,%d,%d,%d,%d,%d,%d,%.6f,%.6f,%.6f,%d,%d,%d,%d\n",id,l.first,l.system,kind,when,eid,num,before,after,amount,ok,open,trade,exp);
 }
}
