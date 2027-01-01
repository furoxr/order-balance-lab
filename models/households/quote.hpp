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
void markTrade(int,int,int,double,double){}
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
