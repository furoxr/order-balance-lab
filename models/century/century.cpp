#include "book.hpp"
#include <cstdint>
using Vec=array<double,K>;
double Q,W;int Y;constexpr double HH=18584.615,GG=32497.893*(28930.7-3995.5-1596.9)/28930.7;
constexpr double G0=872.525,E0=3328.944,A0=143.620,B0=3026.873,N0=799.142,O0=1379.213,H0=5687.653;
constexpr double money=G0+E0+A0+B0+N0+O0+H0;
double clip(double x,double a,double b){return max(a,min(b,x));}
struct RNG{
 uint32_t v;
 double draw(){v^=v<<13;v^=v>>17;v^=v<<5;return (v+.5)/4294967296.;}
 double z(){return draw()+draw()+draw()-1.5;}
};
struct Family{double c=0,share=0,due=0,late=0,income=0,y=0,q=0;};
struct Year{
 double vol=0,price=0,low=0,top=0,gap=0,hdebt=0,gdebt=0,gapG=0,div=0,turn=0,share=0,wealth=0,eqprice=0,wages=0,capacity=0,trade=0,spread=0,cash=0;
};
struct Summary{double data[20]={};};
Summary agg[111];
double hhRate,govRate;
void run(int id,int mode){
 RNG rnd{uint32_t(3456789u*id+1973u)};
 Family h[K];
 double lastDebt=0;double G=G0,E=E0,A=A0,B=B0,N=N0,O=O0;
 double P=1,wp=1,S=1,ss=1,production=1,gLate=0;
 // Distribution rights to the automation stream. Legacy income is separate.
 bool equal=mode>=22||mode==20||mode==16||mode==1||mode==3||mode==5||mode==6||mode==9||mode==11||mode==8||mode==13||mode==14;
 bool open=mode==21||mode==22||mode==25||(mode>=17&&mode<=19)||mode==16||mode==0||mode==1||mode==2||mode==4||mode==7||mode==12;
 bool roll=mode==7||mode==6;
 bool priceWar=mode==4||mode==5;
 double tax=mode==17?.85:mode==18?.9:mode==19?.95:mode==2?.75:mode==10?1.:mode==12?.50:0;
 double payout=mode==9||mode==20?.85:1.;
 double patience[K],need[K],incomeNoise=0,unitShock=0;
 for(int i=0;i<K;i++){
  auto &x=F[i];h[i].c=H0*x.cash;h[i].share=equal?x.w:x.stock;
  h[i].income=Q*(x.labor*.6+x.inc*.4);
  patience[i]=rnd.z();need[i]=rnd.z();
 }
 double sumC=0,sumL=0,sumGap=0,sumP=0,sumY=0,sumTrade=0;int bad=0,first=0,ill=0,ever=0;
 double at10=0,at50=0,last10own=0,last10stock=0,last10idle=0,last10yr=0;
 int streak=0,maxstreak=0,clearH=0,clearG=0;double cbase=0,pbase=0,lowbase=0;
 Year y;
 for(int t=0;t<110*Y;t++){
  const int year=t/Y+1;
  double r=min(1.,(t+1)/(10.*Y));
  if(t==10*Y&&mode==21)for(int j=0;j<K;j++)h[j].share=F[j].w;
  bool broad=mode==11; if(mode==13)r=0;
  double macro=rnd.z();incomeNoise=.78*incomeNoise+.05*macro;unitShock=.8*unitShock+.045*rnd.z();
  double govtBill=(roll?0.:t<40*Y?GG/(40*Y):0.)+GG*govRate*(roll?1.:max(0.,1-t/(40.*Y)))+gLate;
  Market equity,goods,labor;
  double reserve[K],shock[K],askNoise[K];double face[K];
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];
   shock[i]=rnd.z();askNoise[i]=rnd.z();
   // 10 years of equal payments of principal, declining coupon; past arrears follow.
   face[i]=(t<10*Y?HH*x.debt*(1./(10*Y)+hhRate*(1-t/(10.*Y))):0.);
   b.due=face[i]+b.late;
   reserve[i]=Q*x.w*P*(.85+.15*patience[i]);
   if(open&&t>=1&&((mode!=21&&mode!=22)||t>=10*Y)){
    double target=reserve[i]+b.due,spare=b.c-target; if(mode==25)spare=b.c-2*reserve[i]-b.due;
    double ref=max(1e-8,.82*S+.18*ss);
    if(spare>0){
     double p=ref*clip(1.02+.07*askNoise[i],.6,1.3);
     equity.buy(i,p,min(.36/Y*spare,.14/Y*b.c)/(p*26553.372));
    }else if(b.share>1e-9){
     double p=ref*clip(.96+.07*askNoise[i]-.12*min(1.,-spare/target),.6,1.3);
     equity.sell(i,p,min((mode==16?.001:.24/Y)*b.share,-.3*spare/(p*26553.372)));
    }
   }
  }
  S=equity.trade(S,[&](int i,int j,double q,double p){double amt=q*p*26553.372;h[i].c-=amt;h[j].c+=amt;h[i].share+=q;h[j].share-=q;});
  double hLate=0;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];
   double paid=min(b.due,max(0.,b.c-.45*P*Q*x.w));
   b.late=b.due-paid;b.c-=paid;B+=.6*paid;N+=.4*paid;
   hLate+=b.late;
   double target=Q*(.55*x.w+.45*x.inc)*clip(1.04+.10*need[i]+.065*shock[i]+incomeNoise,.62,1.46);
   double budget=min(.98*b.c,max(.65*target*P,.94*b.income+.17*max(0.,b.c-1.4*reserve[i])));
   double bid=P*clip(1.1+.06*shock[i]+.045*min(1.,b.c/reserve[i]),.85,1.4);
   for(int j=0;j<2;j++){
    double limit=bid*(1-.085*j),q=min(target*(j?.37:.63),budget/limit);
    goods.buy(i,limit,q);budget-=q*limit;
   }
   if(r<1)labor.sell(i,(.7*wp+.3*P)*clip(.97+.055*askNoise[i],.74,1.1),W*x.labor*(1-r));
   b.y=0;
  }
  // Quote relative to cost and the previous clearing price; poor sell-through cuts asks.
  double cost=(1-(priceWar?.72:.18)*r)*exp(unitShock);
  double capacity=Q*production*clip(1.12+.08*unitShock+.03*macro,.89,1.32);
  double ask=(.58*P+.42*cost)*clip(.91+.14*(production-1),.7,1.08);
  for(int j=0;j<8;j++)goods.sell(K,ask*(.86+.035*j),capacity/8);
  P=goods.trade(P,[&](int i,int,double q,double p){h[i].c-=p*q;E+=p*q;h[i].q+=q;});
  double sales=goods.val;
  production=.75*production+.25*clip(.3+.73*goods.qty/Q,.32,1.10);
  double fiscal=.16*sales,inputs=.04*sales;
  // Fixed-money settlement. Export-sector supplier purchases paid privately from receipts.
  E-=fiscal+inputs;G+=fiscal;O+=inputs;
  double autoPay=(mode==23?.45:mode==24?.75:.60)*sales*r;
  A+=autoPay;E-=autoPay;
  if(r<1){
   double price=(.7*wp+.3*P)*1.08;
   labor.buy(K,price,min(W*(1-r),.60*(1-r)*sales/price));
   wp=labor.trade(wp,[&](int,int i,double q,double p){E-=p*q;h[i].y+=p*q;});
  }
  double distrib=autoPay*payout; if(mode==20){double reinvest=autoPay-distrib;A-=reinvest;E+=reinvest;}A-=distrib;G+=distrib*tax;
  double ubi=distrib*tax;
  // Independent trade income vs a balanced tax pass-through.
  G-=ubi;
  double govpay=min(G,govtBill);G-=govpay;gLate=govtBill-govpay;
  double coupons=govpay/(28930.7-3995.5-1596.9);
  E+=344.6*coupons;O+=9193.3*coupons;B+=2083.5*coupons;
  N+=govpay-(344.6+9193.3+2083.5+2735.1)*coupons;
  double trans=max(0.,G-G0);G-=trans;
  // Purchases of domestic products by overseas sector. Financial payouts to claimants.
  double exports=max(0.,O-O0);O-=exports;E+=exports;
  double bank=max(0.,B-B0)+max(0.,N-N0);B=min(B,B0);N=min(N,N0);
  double profit=max(0.,E-E0);E-=profit;
  double total=G+E+A+B+N+O,stock=0;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];
   b.y+=distrib*(1-tax)*b.share+ubi*x.w+trans*(broad?x.w:.25*x.w+.75*x.trans)+
    profit*(broad?x.w:.65*x.other+.35*x.inc)+bank*(broad?x.w:.5*x.stock+.5*x.cash)+2735.1*coupons*(broad?x.w:x.cash);
   b.c+=b.y;b.income=.55*b.income+.45*b.y;
   total+=b.c;stock+=b.share;
   assert(b.c>=-1e-6&&b.share>=-1e-8);
  }
  assert(abs(total-money)<1e-5&&abs(stock-1)<1e-6);
  assert(min({G,E,A,B,N,O})>=-1e-6);
  ss=.9*ss+.1*(.15+(.85*distrib*(1-tax)/(.6*Q)));
  y.vol+=goods.qty/Y/Q;y.price+=P/Y;y.wages+=labor.val;y.trade+=equity.val*26553.372;
  y.capacity+=capacity/Y/Q;y.div+=distrib;y.gap+=hLate/Y;y.gapG+=gLate/Y;
  lastDebt=hLate;y.hdebt=hLate;y.gdebt=gLate;y.eqprice=S;
  if(t%Y==Y-1){
   for(int i=0;i<K;i++){
    auto &x=F[i];auto &b=h[i];double q=b.q/(Y*Q*x.w);
    if(x.q<=2)y.low+=b.q/(Y*Q*.4);
    if(x.q==5){y.top+=b.q/(Y*Q*.2);y.share+=b.share;y.wealth+=b.c;}
    if(q<.6)y.spread+=x.w;
    y.cash+=b.c;b.q=0;
   }
   y.wealth/=max(1e-8,y.cash);
   double data[]={y.vol,y.low,y.top,y.price,y.share,y.wealth,y.hdebt,y.gdebt,y.trade,y.wages,y.spread,y.capacity,y.div,double(y.trade<eps),y.cash};
   for(int j=0;j<15;j++)agg[year].data[j]+=data[j];
   if(year==1){cbase=y.vol;pbase=y.price;lowbase=y.low;}
   if(year>=10&&hLate<=.001&&!clearH)clearH=year-10+1;
   if(year>=40&&!roll&&gLate<=.001&&!clearG)clearG=year-10+1;
   if(year>10){
    assert(mode==13||y.wages==0);
    bool stressed=y.vol<.8||y.low<.6||hLate>1||gLate>1;
    streak=stressed?streak+1:0;maxstreak=max(maxstreak,streak);
    if(streak==5&&!first)first=year-10;
    bad+=stressed;ill+=y.trade<eps;
    if(year==20)at10=y.vol;
    if(year==60)at50=y.vol;
    if(year>100){
     sumC+=y.vol/10;sumL+=y.low/10;sumP+=y.price/10;sumGap+=y.spread/10;
     last10own+=y.share/10;last10stock+=y.wealth/10;sumTrade+=y.trade/10;
     last10yr+=stressed;
    }
   }
   ever+=hLate>1||gLate>1;
   y=Year{};
  }
 }
 printf("%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d,%d,%d,%.6f,%.6f,%.6f,%d,%d,%.6f,%.6f,%.6f\n",id,mode,at10,at50,sumC,sumL,sumP,sumGap,last10own,last10stock,sumTrade,lastDebt,gLate,first,bad,ever,maxstreak,last10yr,A,P,clearH,clearG,cbase,pbase,lowbase);
}
int main(int argc,char**argv){
 load();int mode=atoi(argv[1]),n=atoi(argv[2]);
 Y=mode==8?4:mode==14?24:12;Q=22632.8/Y;W=13699.1/Y;hhRate=.0422/Y;govRate=.035/Y;
 for(int i=1;i<=n;i++)run(i,mode);
 for(int t=1;t<=110;t++){
  fprintf(stderr,"%d,%d",mode,t);for(int j=0;j<15;j++)fprintf(stderr,",%.8f",agg[t].data[j]/n);
  fprintf(stderr,"\n");
 }
}
