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
void markTrade(int t,int r,int e,double size,double rate);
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
   markTrade(t,r,e,v,deal.rate);left[e]-=v;a[i].net-=v;a[j].net+=v;trades[i][j]+=v;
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
struct Log{ int hh=0,g=0,firm=0; double hc=0,ec=0,ac=0,gc=0,paid[2]={},ht=0;int first=0,system=0,resolved=0,recovery=0,who=0;double total=0;int fin=0,bank=0;};
void markStart(int t,const Account *a);
int tenor=0;double offer=0;int scope=0;
void observeMonth(int,double,double,double);
Log simulate(int id,const Month* seq,int D,double view,double clip,double reserve,int mode){
 double renewal[48][23]={};M repayment[48]={};
 Account a[7];M arrears={};Log log;bool last=false,priorFin=false;
 for(int i=0;i<7;i++){
  a[i].base=initial[i];a[i].cash=initial[i];a[i].goal=initial[i]*(i==0?1:reserve);a[i].trust.fill(1);
 }
 double alpha=mode>=11?(mode==11?.25:mode==12?.5:.75):0;
 // Nonbank funding from offshore (edge 17); banks funded by nonbanks (edge 14).
 double nbRoll=1653.7*alpha,bRoll=(280.+525.5)*alpha;
 for(int t=0;t<24;t++){
  Month m=seq[t];Session s;M bill=m.due;
  if(tenor){
    for(int e=0;e<23;e++)m.cap[e]+=offer*renewal[t][e];
    for(int i=0;i<7;i++)for(int j=0;j<7;j++)bill[i][j]+=repayment[t][i][j];
  }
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
  markStart(t,s.a);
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
  M before=bill;
  int bad=0;double unpaid=settle(a,bill,bad);arrears=bill;
  if(tenor)for(int e=0;e<23;e++)if(e>=5||scope){
    int i=lender[e],j=borrower[e];
    double paid=s.trades[i][j]*(before[i][j]>eps?max(0.,1-bill[i][j]/before[i][j]):0.);
    renewal[t+tenor][e]=paid;
    repayment[t+tenor][j][i]+=paid*(1+.0422*tenor/12);
  }
  double pc=m.due[3][2]*(1-bill[3][2]/before[3][2]);
  log.paid[t/12]+=pc;
  if(sum(bill[3])>eps&&!log.hh)log.hh=t+1;
  if(sum(bill[0])>eps&&!log.g)log.g=t+1;
  if(sum(bill[2])>eps&&!log.firm)log.firm=t+1;
  log.hc=a[3].cash;log.ec=a[2].cash;log.ac=a[1].cash;log.gc=a[0].cash;
  log.ht+=sum(bill[3]);
  observeMonth(t,pc,a[3].cash,sum(bill[3]));
  nbRoll=min(nbRoll,s.trades[6][5])*(nf>eps?max(0.,1-bill[6][5]/nf):0);
  bRoll=min(bRoll,s.trades[5][4])*(bf>eps?max(0.,1-bill[5][4]/bf):0);
  if(unpaid>eps&&!log.first){
   log.first=t+1;
   for(int i=0;i<7;i++)if(sum(bill[i])>eps)log.who|=1<<i;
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
 }
 return log;
}
