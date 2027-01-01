#include "local.hpp"
void markTrade(int,int,int,double,double){}
void markStart(int,const Account*){}
struct Record{Month m;double fixed[18];};
struct Summary{double wages=0,cut=0,fee=0,tax=0,orders=0,cons=0,cash=0,hh=0,rehire=0,returning=0,margin=0;};
Summary stats[11][4][24]; int mode,ix;
void observeMonth(int t,double paid,double cash,double unpaid){
 auto &s=stats[mode][ix][t];s.cons+=paid;s.cash+=cash;s.hh+=(unpaid>eps);
}
int main(){
 double h[90];assert(fread(h,8,90,stdin)==90);copy(h,h+7,initial.begin());
 for(int e=0;e<23;e++){lender[e]=h[7+2*e];borrower[e]=h[8+2*e];}
 Record seq[48];static_assert(sizeof(Record)==90*8);
 puts("id,mode,share,first,system,fin,hh,g,firm,Hcash,Ecash,Acash,Gcash,paid1,paid2,orders2,loss2,fee2,tax2,margin2,hhArrearsMonths");
 for(int id=0;fread(seq,sizeof(Record),48,stdin)==48;id++){
  if(!id)continue;
  for(mode=0;mode<11;mode++)for(ix=mode==0?0:1;ix<4;ix++){
   double share=ix?(ix*2-1)*.1:0,order2=0,loss2=0,fee2=0,tax2=0,margin2=0;
   Month m[24];double prev[24]={};double smoothed=0;
   for(int t=0;t<24;t++){
    m[t]=seq[t].m;auto &p=m[t].due;
    auto &s=stats[mode][ix][t];
    // E->H combines labor and nonlabor flows. Remove wages only.
    double wage=p[2][3]*(13699.1/(28017.8-5186.3));
    double gross=prev[t]=wage*share*min(1.,(t+1)/(mode==8?24.:12.));
    double recovered=mode==1&&t>=6?.5*prev[t-6]:0;
    double loss=gross-recovered+(mode==10?.4*smoothed:0),fee=gross*(mode==2?.10:mode==3?.50:.25);
    double tax=min(p[3][0],loss*(mode==6?0.:(28017.8-24587.2)/28017.8));
    double recycle=mode==7?.5*(gross-fee):0;
    double corp=mode==9?.15*max(0.,gross-fee):0;
    double spendShare=mode==4?.5:mode==5?1.:.8;
    smoothed+=(spendShare*(loss-tax-recycle)-smoothed)/3;
    double spend=min(smoothed,p[3][2]);
    p[2][3]-=loss-recycle;p[2][1]+=fee;p[3][0]-=tax;p[3][2]-=spend;p[2][0]+=corp;
    double margin=loss-fee-spend-recycle-corp;
    s.wages+=wage;s.cut+=loss;s.fee+=fee;s.tax+=tax-corp;s.orders+=p[3][2];s.rehire+=recovered;s.returning+=recycle;s.margin+=margin;
    if(t>=12){order2+=p[3][2];loss2+=loss;fee2+=fee;tax2+=tax-corp;margin2+=margin;}
    assert(abs(margin+(spend+tax+recycle-loss)+fee-tax+corp)<1e-6);
   }
   auto l=simulate(id,m,10,.55,.35,.30,0);
   printf("%d,%d,%d,%d,%d,%d,%d,%d,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n",id,mode,ix?ix*20-10:0,l.first,l.system,l.fin,l.hh,l.g,l.firm,l.hc,l.ec,l.ac,l.gc,l.paid[0],l.paid[1],order2,loss2,fee2,tax2,margin2,l.ht);
  }
 }
 FILE *f=fopen("monthly_mean.csv","w");
 fprintf(f,"mode,share,t,baseWage,wageLoss,aiFee,taxLoss,orders,paidCurrent,Hcash,hhLate,rehired,dividends,EflowDelta\n");
 for(mode=0;mode<11;mode++)for(ix=mode==0?0:1;ix<4;ix++)for(int t=0;t<24;t++){
  auto &s=stats[mode][ix][t];fprintf(f,"%d,%d,%d",mode,ix?ix*20-10:0,t+1);
  for(double v:{s.wages,s.cut,s.fee,s.tax,s.orders,s.cons,s.cash,s.hh,s.rehire,s.returning,s.margin})fprintf(f,",%.7f",v/10000);
  fprintf(f,"\n");
 }
}
