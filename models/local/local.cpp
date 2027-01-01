#include <cstdio>
#include <algorithm>
#include <array>
#include <cmath>
#include <cassert>
#include <cstdint>
using namespace std;
constexpr double eps=1e-6;
using V=array<double,7>;
using M=array<V,7>;
struct Month{M due;double cap[23];};
int lender[23],borrower[23];V initial;
double sum(const V& a){double s=0;for(double v:a)s+=v;return s;}
uint32_t coin(uint32_t n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
double draw(int path,int t,int r,int e,int k=0){
 return coin(coin(path*123457u+t)*719u+unsigned(r*1000+e*10+k))/4294967296.;
}
struct Ticket{double size,rate;};
struct Account{
 double cash,goal,base,net,owed,incoming,last=4.22,ewtime=4;
 V trust;
 void observe(const V& bill,const V& receipts){
  owed=sum(bill);incoming=sum(receipts);net=cash+incoming-owed;
 }
 // Local desired cash. Bid for funds below target; fund others out of excess.
 Ticket request(int r)const{
  double shortage=max(0.,goal-net);
  double urgency=net<0?1:0;
  return {shortage,last-.16+.05*r+.15*urgency+.025*(ewtime-4)};
 }
 Ticket respond(int j,Ticket bid,double limit,int r,double lot)const{
  double supply=max(0.,net-goal);
  double ask=last+.16-.033*r+.25*(1-trust[j]);
  if(bid.size<=eps||bid.rate<ask||supply<=eps)return {};
  return {min({bid.size,limit,supply,lot}),.5*(bid.rate+ask)};
 }
};
struct Session{
 Account a[7];double left[23];M trades={};
 void round(const Month& m,int id,int t,int r,double view,double clip){
  // Asynchronous exchange of bilateral tickets. No agent sees any other ledger.
  int start=int(23*draw(id,t,r,24)),stride=1+int(22*draw(id,t,r,25));
  for(int h=0;h<23;h++){
   int e=(start+h*stride)%23;
   if(left[e]<=eps)continue;
   int i=lender[e],j=borrower[e];
   if(draw(id,t,r,e)>min(1.,view+.04*min(r-1,8)+.08*(a[i].trust[j]-1)))continue;
   Ticket bid=a[j].request(r);
   auto deal=a[i].respond(j,bid,left[e],r,m.cap[e]*min(1.,clip*(.65+.7*draw(id,t,r,e,1))));
   double v=deal.size;if(v<=eps)continue;
   left[e]-=v;a[i].net-=v;a[j].net+=v;trades[i][j]+=v;
   for(int l:{i,j})a[l].last=.92*a[l].last+.08*deal.rate;
  }
 }
};
double gap(const Account *a){double s=0;for(int i=0;i<7;i++)s+=max(0.,-a[i].net);return s;}
// Each payer distributes available money pro rata. Unpaid amounts remain outstanding.
double settle(Account *a,M& bill,int& bad){
 M original=bill;
 for(int pass=0;pass<500;pass++){
  V in={};double vol=0;
  for(int i=0;i<7;i++){
   double need=sum(bill[i]),amount=min(need,a[i].cash);if(amount<=1e-10)continue;
   double f=amount/need;vol+=amount;a[i].cash-=amount;
   for(int j=0;j<7;j++){double pay=bill[i][j]*f;in[j]+=pay;bill[i][j]-=pay;}
  }
  for(int i=0;i<7;i++)a[i].cash+=in[i];
  if(vol<1e-8)break;
  assert(pass<499);
 }
 double unpaid=0,cash=0;
 for(int i=0;i<7;i++){
  double rem=sum(bill[i]);unpaid+=rem;bad+=rem>eps;cash+=a[i].cash;
  assert(a[i].cash>=-eps);
  for(int j=0;j<7;j++)if(original[i][j]>eps)a[j].trust[i]=.7*a[j].trust[i]+.3*(1-bill[i][j]/original[i][j]);
 }
 assert(abs(cash-sum(initial))<1e-5);
 return unpaid;
}
struct Log{int first=0,system=0,resolved=0,recovery=0,who=0;double total=0;int fin=0,bank=0;};
FILE *audit;
Log simulate(int id,const Month* seq,int D,double view,double clip,double reserve,int mode){
 Account a[7];M arrears={};Log log;bool last=false,priorFin=false;
 for(int i=0;i<7;i++){
  a[i].base=initial[i];a[i].cash=initial[i];a[i].goal=initial[i]*(i==0?1:reserve);a[i].trust.fill(1);
 }
 double alpha=mode>=11?(mode==11?.25:mode==12?.5:.75):0;
 // Nonbank funding from offshore (edge 17); banks funded by nonbanks (edge 14).
 double nbRoll=1653.7*alpha,bRoll=(280.+525.5)*alpha;
 for(int t=0;t<24;t++){
  Month m=seq[t];Session s;M bill=m.due;
  bill[5][6]+=nbRoll;bill[4][5]+=bRoll;
  m.cap[17]+=nbRoll;m.cap[14]+=bRoll;
  assert(lender[17]==6&&borrower[17]==5&&lender[14]==5&&borrower[14]==4);
  for(int i=0;i<7;i++)for(int j=0;j<7;j++)bill[i][j]+=arrears[i][j];
  for(int i=0;i<7;i++){
   V in={};for(int j=0;j<7;j++)in[j]=bill[j][i];
   s.a[i]=a[i];s.a[i].observe(bill[i],in);
  }
  copy(m.cap,m.cap+23,s.left);
  int dur[7];double startnet[7];double forecast=0;
  for(int i=0;i<7;i++){
   if(mode==8&&i==0)s.a[i].goal=initial[i]+.5*s.a[i].owed;
   if(mode==9&&i==0)s.a[i].goal=.6*initial[i];
   startnet[i]=s.a[i].net;dur[i]=startnet[i]<-eps?-1:0;
  }
  double g=gap(s.a),mid=0;int find=g<eps?0:-1;
  for(int r=1;r<=D;r++){
   s.round(m,id,t,r,view,clip);
   for(int i=0;i<7;i++)if(dur[i]<0&&s.a[i].net>=-eps)dur[i]=r;
   if(r==D/2){
    mid=gap(s.a);
    for(int i=0;i<7;i++)if(s.a[i].net<-eps){
     double progress=s.a[i].net-startnet[i];
     forecast=max(forecast,progress<=eps?999.:min(999.,r*(-startnet[i])/progress));
    }
   }
   if(find<0&&gap(s.a)<=eps)find=r;
  }
  double finalgap=gap(s.a),vol=0;
  for(int i=0;i<7;i++){
   a[i]=s.a[i];vol+=sum(s.trades[i]);
   for(int j=0;j<7;j++)bill[i][j]+=s.trades[i][j];

   if(dur[i])a[i].ewtime=.7*a[i].ewtime+.3*(dur[i]<0?D:dur[i]);
  }
  double nf=bill[6][5],bf=bill[5][4];
  int bad=0;double unpaid=settle(a,bill,bad);arrears=bill;
  nbRoll=min(nbRoll,s.trades[6][5])*(nf>eps?max(0.,1-bill[6][5]/nf):0);
  bRoll=min(bRoll,s.trades[5][4])*(bf>eps?max(0.,1-bill[5][4]/bf):0);
  if(unpaid>eps&&!log.first){
   log.first=t+1;
   for(int i=0;i<7;i++)if(sum(bill[i])>eps)log.who|=1<<i;
   if(mode==0){
    fprintf(audit,"%d,%d",id,t+1);
    for(double x:startnet)fprintf(audit,",%.12f",x);
    for(auto &acct:s.a)fprintf(audit,",%.12f",acct.net);
    for(double x:m.cap)fprintf(audit,",%.12f",x);
    for(double x:s.left)fprintf(audit,",%.12f",x);
    fprintf(audit,"\n");
    auto shadow=s;
    for(int r=D+1;r<=60;r++){
     shadow.round(m,id,t,r,view,clip);
     if(gap(shadow.a)<eps){log.resolved=r;break;}
    }
   }
  }
  if(unpaid<eps&&log.first&&!log.recovery)log.recovery=t+1;
  bool serious=bad>=2&&unpaid>=100;
  int mask=0;for(int i=0;i<7;i++)if(sum(bill[i])>eps)mask|=1<<i;
  bool fin=serious&&((mask&48)!=0);
  if(fin&&priorFin&&!log.fin)log.fin=t+1;
  if((mask&48)&&!log.bank)log.bank=t+1;
  priorFin=fin;
  if(serious&&last&&!log.system)log.system=t+1;
  last=serious;log.total+=unpaid;
  if(mode==0)fprintf(stderr,"%d,%d,%.5f,%.5f,%.5f,%d,%.5f,%d,%.5f,%.6f,%d\n",id,t+1,g,mid,finalgap,find,vol,bad,unpaid,forecast,mask);
 }
 return log;
}
int main(){
 audit=fopen("audit.csv","w");double h[53];if(fread(h,8,53,stdin)!=53)return 1;
 copy(h,h+7,initial.begin());
 for(int e=0;e<23;e++){lender[e]=h[7+2*e];borrower[e]=h[8+2*e];}
 Month seq[24];static_assert(sizeof(Month)==72*8);
 puts("id,mode,first,system,resolved,recovery,mask,arrearsMonths,fin,bank");
 fprintf(stderr,"id,t,start,mid,gap,find,volume,bad,unpaid,estRound,mask\n");
 for(int id=1;fread(seq,sizeof(Month),24,stdin)==24;id++){
  int mode=0;
  Month smooth[24];copy(seq,seq+24,smooth);
  double R[12]={559.93544593071,313.12168524684,384.86257703579,837.3401242485301,335.51218322742005,495.7614815687,334.00987555578996,360.03273584142,557.8745192382399,368.94011860277,357.09946724591003,484.38401553925},O[12]={654.55060829992,620.62311867301,548.96291585365,622.31598405076,628.16064531116,616.0667571550699,766.31775017727,526.8296881188,584.77486634026,773.0036664803599,539.67716572283,629.13325114853};
  for(int t=0;t<24;t++){
   auto &m=smooth[t];double old=m.due[0][2]/.21,adj=old*(625.86803478/O[t%12]-1);
   m.due[0][2]+=.21*adj;m.due[0][3]+=.65*adj;
   double shares[5]={344.6,2735.1,2083.5,28930.7-3995.5-1596.9-344.6-2735.1-2083.5-9193.3,9193.3};
   for(int j=0;j<5;j++)m.due[0][2+j]+=.14*adj*shares[j]/(28930.7-3995.5-1596.9);
   for(int j:{2,3})m.due[j][0]*=449.07285244/R[t%12];
  }
  for(int d:{10,6,15,20,10,10,10,10,10,10,10,10,10,10}){
   Log x=simulate(id,mode==10?smooth:seq,d,mode==4?1:mode==5?.25:.55,mode==6?.65:.35,mode==7?.1:.3,mode);
   printf("%d,%d,%d,%d,%d,%d,%d,%.5f,%d,%d\n",id,mode,x.first,x.system,x.resolved,x.recovery,x.who,x.total,x.fin,x.bank);mode++;
  }
 }
}
