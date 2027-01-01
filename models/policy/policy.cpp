#include "quote.hpp"
#include <vector>
#include <fstream>
#include <sstream>
#include <string>
const int K=40;
struct HH{int q,thin,high,eq;double w,inc,labor,spend,cash,debt,pay,stock,other,trans;} F[K];
void load(){
 ifstream f("groups.csv");string s;getline(f,s);
 for(auto &x:F){getline(f,s);replace(s.begin(),s.end(),',',' ');istringstream a(s);double n,h,r;
 a>>x.q>>x.thin>>x.high>>x.eq>>x.w>>n>>x.inc>>x.labor>>x.spend>>x.cash>>x.debt>>x.pay>>x.stock>>h>>r>>x.other>>x.trans;assert(a);
 }
 for(auto k:{&HH::inc,&HH::labor,&HH::spend,&HH::cash,&HH::debt,&HH::pay,&HH::stock,&HH::other,&HH::trans}){
  double s=0;for(auto &x:F)s+=x.*k*x.w;
  for(auto &x:F)x.*k=x.*k*x.w/s;
 }
}
struct Order{int i;double p,q;};
struct Market{
 Order b[150],s[150];int nb=0,ns=0;double qty=0,val=0;
 void buy(int i,double p,double q){if(q>eps)b[nb++]={i,p,q};}
 void sell(int i,double p,double q){if(q>eps)s[ns++]={i,p,q};}
 template<class T>double trade(double last,T settle){
  sort(b,b+nb,[](auto x,auto y){return x.p>y.p;});
  sort(s,s+ns,[](auto x,auto y){return x.p<y.p;});
  int i=0,j=0;
  while(i<nb&&j<ns&&b[i].p>=s[j].p){
   auto &x=b[i],&y=s[j];double v=min(x.q,y.q),p=(x.p+y.p)/2;
   assert(x.i!=y.i&&p>0);settle(x.i,y.i,v,p);qty+=v;val+=v*p;
   x.q-=v;y.q-=v;if(x.q<eps)i++;if(y.q<eps)j++;
  }
  return qty>eps?val/qty:last;
 }
};
struct Wallet{double bal,stock,arrears=0,oldTax=0,unpaid[4]={};};
struct Flow{double wage=0,other=0,gov=0,loan=0,due=0,tax=0,basket=0,available=0,investment=0,orders=0,buy=0,units=0,sold=0,work=0;};
struct Group{double units=0,late=0,shortage=0,sales=0,liquid=0,wages=0;};
struct MonthResult{double quantity=0,amount=0,labor=0,wage=0,P=0,W=0,A=0,V=0,miss=0,debt=0,principal=0,low=0;};
struct Result{double amt=0,pool=0,actual=0,levy=0;int run[5]={},peak[5]={};double worst[4]={};MonthResult t[24];Group g[K];double ever=0;int first=0;};
double cut(double x,double a,double b){return max(a,min(b,x));}
Result simulate(const Month* seq,int id,double target,int policy,double rate){
 int mode=0;double fund=0,oldDue=0;
 Account a[7];Wallet h[K];bool late[K]={};M arrears={};Result res={};
 for(int i=0;i<7;i++){a[i].cash=initial[i];a[i].goal=initial[i]*(i==0?1:.30);a[i].trust.fill(1);}
 for(int i=0;i<K;i++){h[i].bal=initial[3]*F[i].cash;h[i].stock=26553.372*F[i].stock;}
 double P=1,W=1,A=1,sales=1;
 for(int t=0;t<24;t++){
  auto &out=res.t[t];double r=target*min(1.,(t+1)/12.);
  double fee=(mode==1?.1:mode==2?.5:.25);
  Month m=seq[t];M bill=m.due;Flow u[K]={};
  double w0=bill[2][3]*13699.1/(28017.8-5186.3),other=bill[2][3]-w0,transfer=bill[0][3],tax=bill[3][0];
  double desired=bill[3][2],service=bill[3][4]+bill[3][5],loans=bill[4][3]+bill[5][3];
  double scale=mode==6?1:cut(.55+.45*sales,.55,1.04);
  double ai=w0*r*scale;
  Market job,goods,asset;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];auto &f=u[i];
   f.basket=desired*(.55*x.spend+.45*x.inc);
   f.due=x.pay*service+b.arrears;f.gov=transfer*(.75*x.trans+.25*x.w);
   f.other=other*(.65*x.other+.35*x.inc);
   double cushion=b.bal/(f.basket+f.due+eps);
   double limit=(.7*W+.3*1.)*(.96+.055*min(1.,cushion/3)+.12*(draw(id,t,i,1)-.5)+.05*(draw(id,0,i,2)-.5));
   for(int j=0;j<3;j++)job.sell(i,limit*(.84+.10*j),w0*x.labor/3*(policy==4?(1-r):1.));
  }
  // Bid limits per standard labor unit; displaced units replaced by AI.
  for(int j=0;j<4;j++)job.buy(K,(.6*W+.4)*(1.172-.04*j)*(mode==7?.95:1)*(.98+.02*sales),w0*(1-r)*scale/4);
  W=job.trade(W,[&](int,int i,double q,double p){u[i].work+=q;u[i].wage+=q*p;});
  bill[2][3]=other+job.val;bill[2][1]+=fee*ai;
  double pool=policy==6?max(0.,w0-job.val-fee*ai):ai*(1.-fee),budgetP=rate*pool;
  bool debtPolicy=policy==3||policy==8||policy==9;double levy=policy>=7?min(budgetP,.1224*max(0.,w0-job.val)):0;
  bill[2][0]+=levy;budgetP-=levy;
  double recycled=budgetP,weight[K]={},den=0,disc=0,credit=0;
  if(policy==2){fund+=budgetP;recycled=t%3==2?fund:0;if(t%3==2)fund=0;}
  if(policy==5){
   recycled=0;
   disc=min(.5*P,budgetP/(desired*(job.qty+ai)/w0*1.04+eps));
  }
  for(int i=0;i<K;i++){
   if(policy==1)weight[i]=max(0.,w0*F[i].labor-u[i].wage);
   else if(debtPolicy)weight[i]=u[i].due;
   else if(policy==4)weight[i]=u[i].work;
   else weight[i]=F[i].w;
   den+=weight[i];
  }
  if(debtPolicy)recycled=min(recycled,den);
  if(den<eps)recycled=0;
  for(int i=0;i<K;i++)weight[i]=recycled*weight[i]/max(eps,den);
  res.pool+=pool;res.levy+=levy;
  double rest=policy==9?budgetP-recycled:0;recycled+=rest;bill[2][3]+=recycled;
  bill[4][3]=bill[5][3]=0;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];auto &f=u[i];
   if(!debtPolicy)f.other+=weight[i];else {f.investment=weight[i];f.other+=rest*x.w;}
   double before=w0*x.labor+f.gov+f.other,earned=f.wage+f.gov+f.other;
   double ratio=cut(earned/(before+eps),0,1);
   f.loan=x.pay*loans*(mode==3?1:ratio);
   bill[4][3]+=.6*f.loan;bill[5][3]+=.4*f.loan;
   f.tax=max(0.,tax*x.inc-.1224*(w0*x.labor-f.wage))+b.oldTax;
   double save=earned+f.loan-f.tax-f.due+f.investment-f.basket*P;
   double buffer=(f.basket*P+f.due)*2;
   double surplus=b.bal+save-buffer;
   double anchor=.8*A+.20*cut(.7+.3*sales,.4,1.2);
   double jitter=(draw(id,t,i,3)-.5)*.12;
   if(mode==8)continue; if(surplus>0){
    double p=anchor*(1.01+jitter+.035*min(1.,surplus/(buffer+eps)));
    double budget=min(.06*b.bal,.04*surplus);
    asset.buy(i,p,budget/p);
   }else{
    double p=anchor*(1.02+jitter-.13*min(1.,-surplus/(buffer+eps)));
    asset.sell(i,p,min(b.stock,-.6*surplus/max(.01,A)));
   }
  }
  A=asset.trade(A,[&](int i,int j,double q,double p){
   h[i].bal-=q*p;h[j].bal+=q*p;h[i].stock+=q;h[j].stock-=q;u[j].sold+=q*p;
  });
  double budget=0;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];auto &f=u[i];
   double avail=max(0.,b.bal+f.wage+f.other+f.gov+f.loan-f.tax);
   double cover=avail/(f.due+f.basket*P+eps);
   double basic=(mode==5?.45:.65)*f.basket*P;
   double cap=max(min(basic,avail),avail-f.due+f.investment);
   double want=f.basket*cut(1+.14*(1-P),.85,1.18);
   double p=(.72*P+.28)*(1.105+.065*min(1.,cover/2)+.10*(draw(id,t,i,4)-.5));
   for(int j=0;j<2;j++){
    double quote=p*(1-.09*j),q=min(.5*want,cap/quote);goods.buy(i,quote+disc,q);cap-=q*quote;
   }
  }
  // Supplier offers respond to unit payroll and AI cost; no posted transaction price.
  double cost=.57+.43*(job.val+fee*ai)/(w0*scale);
  double capacity=desired*(job.qty+ai)/w0*1.04;
  for(int j=0;j<6;j++)goods.sell(K,(.5*P+.5*cost)*(.80+.046*j),capacity/6);
  P=goods.trade(P,[&](int i,int,double q,double p){u[i].buy+=(p-disc)*q;credit+=disc*q;u[i].units+=q;});
  res.amt+=recycled+credit;
  assert(credit<=budgetP+1e-6);
  bill[3].fill(0);
  for(int i=0;i<K;i++){
   auto &f=u[i];
   double cash=h[i].bal+f.wage+f.other+f.gov+f.loan;
   double tx=min(cash,f.tax),sp=min(cash-tx,f.buy),ds=min(f.due,max(0.,cash-tx-sp)+f.investment);
   bill[3][0]+=tx;bill[3][2]+=sp;bill[3][4]+=.6*ds;bill[3][5]+=.4*ds;
   f.available=max(0.,cash+f.investment-tx-sp-ds-2*(f.basket*P+f.due));budget+=f.available;
  }
  // Other sectors' due payments; household debts are carried by each separate group.
  for(int i=0;i<7;i++)if(i!=3)for(int j=0;j<7;j++)bill[i][j]+=arrears[i][j];
  Session s;copy(m.cap,m.cap+23,s.left);
  for(int i=0;i<7;i++){
   V in={};for(int j=0;j<7;j++)in[j]=bill[j][i];s.a[i]=a[i];s.a[i].observe(bill[i],in);
  }
  // Aggregated household offers limited to groups with free funds; no household pooling.
  s.a[3].goal=s.a[3].net-budget;
  for(int k=1;k<=10;k++)s.round(m,id,t,k,.55,.35);
  for(int i=0;i<7;i++){a[i].last=s.a[i].last;for(int j=0;j<7;j++)bill[i][j]+=s.trades[i][j];}
  double invest=sum(s.trades[3]);
  assert(invest<=budget+1e-5);
  V fraction;fraction.fill(1);V outgo={};for(int i=0;i<7;i++)outgo[i]=sum(bill[i]);
  M paid={};
  // A clearing fixed point with no transfers of one household's cash to another.
  auto hhPay=[&](bool close){
   V trunc={};
   for(int i=0;i<K;i++){
    auto &f=u[i];auto &b=h[i];double cash=b.bal;
    int j0=0;for(int sender:{2,0,4,5}){
     double receivable=b.unpaid[j0]+(sender==2?f.wage+f.other+f.investment:sender==0?f.gov:sender==4?.6*f.loan:.4*f.loan);
     cash+=receivable*fraction[sender];
     if(close)b.unpaid[j0]=receivable*(1-fraction[sender]);
     j0++;
    }
    double protectedPay=min(f.due,f.investment*fraction[2]);cash-=protectedPay;
    double tx=min(f.tax,cash);cash-=tx;
    double sp=min(cash,f.buy);cash-=sp;
    double ds=min(f.due-protectedPay,cash);cash-=ds;ds+=protectedPay;
    double inv=min(cash,budget>eps?invest*f.available/budget:0.);
    trunc[0]+=tx;trunc[2]+=sp;trunc[4]+=.6*ds;trunc[5]+=.4*ds;
    if(invest>eps)for(int j=0;j<7;j++)trunc[j]+=inv*s.trades[3][j]/invest;
    if(close){
     b.bal=cash-inv;b.oldTax=f.tax-tx;b.arrears=f.due-ds;
     double q=f.buy>eps?sp/f.buy*f.units:0;
     out.quantity+=q;out.amount+=sp;out.debt+=ds;out.principal+=f.due;
     if(b.arrears>1e-6){late[i]=true;out.miss+=F[i].w;}
     if(t>=12){
      auto &g=res.g[i];g.units+=q;g.wages+=f.wage*fraction[2];g.sales+=f.sold;g.liquid=b.bal;
     }
     res.g[i].late=late[i];out.low+=b.arrears;
    }
   }
   return trunc;
  };
  for(int k=0;k<200;k++){
   paid[3]=hhPay(false);double change=0;
   for(int i=0;i<7;i++)if(i!=3){
    double avail=a[i].cash+paid[3][i];
    for(int j=0;j<7;j++)if(j!=3)avail+=bill[j][i]*fraction[j];
    double z=outgo[i]>eps?min(1.,avail/outgo[i]):1;
    change=max(change,abs(z-fraction[i]));fraction[i]=z;
   }
   if(change<1e-12)break;assert(k<199);
  }
  paid[3]=hhPay(true);
  for(int i=0;i<7;i++)if(i!=3)for(int j=0;j<7;j++){
   paid[i][j]=fraction[i]*bill[i][j];arrears[i][j]=bill[i][j]-paid[i][j];
  }
  double total=0,stk=0;a[3].cash=0;
  for(auto &b:h){a[3].cash+=b.bal;stk+=b.stock;assert(b.bal>=-eps&&b.stock>=-eps);}
  for(int i=0;i<7;i++){
   if(i!=3){a[i].cash-=sum(paid[i]);for(int j=0;j<7;j++)a[i].cash+=paid[j][i];}
   if(a[i].cash<0&&a[i].cash> -eps)a[i].cash=0;
   assert(a[i].cash>=-eps);total+=a[i].cash;
   for(int j=0;j<7;j++)if(bill[j][i]>eps)a[i].trust[j]=.7*a[i].trust[j]+.3*paid[j][i]/bill[j][i];
  }
  if(abs(total-sum(initial))>1e-4)fprintf(stderr,"id %d t %d diff %f stock %f H incoming %f gov %f E %f loan %f before %f after %f\n",id,t,total-sum(initial),stk,s.trades[4][3]+s.trades[5][3],bill[0][3],bill[2][3],bill[4][3],transfer,w0);assert(abs(total-sum(initial))<1e-4 &&abs(stk-26553.372)<1e-4);
  res.actual+=(recycled+oldDue)*fraction[2]+credit*(goods.val>credit+eps?out.amount/(goods.val-credit):0.);
  oldDue=(recycled+oldDue)*(1-fraction[2]);
  double bad[4]={out.low/out.principal,1-min(fraction[1],fraction[2]),1-fraction[0],1-min(fraction[4],fraction[5])};
  for(int j=0;j<4;j++){
   res.worst[j]=max(res.worst[j],bad[j]);res.run[j]=bad[j]>=.05?res.run[j]+1:0;
   res.peak[j]=max(res.peak[j],res.run[j]);
  }
  out.P=P;out.W=W;out.A=A;out.V=asset.val;out.wage=job.val*fraction[2];out.labor=job.qty;
  sales=.65*sales+.35*(out.amount/desired);
  if(t==23)for(int i=0;i<K;i++)if(late[i])res.ever+=F[i].w;
 }
 return res;
}
struct Packet{Month m;double fixed[18];};
struct Stats{
 double levy=0,n=0,c=0,base=0,wage=0,late=0,ever=0,due=0,ret=0,act=0,pool=0,con=0,hh=0,biz=0,gov=0,all=0,dual=0,strict=0,weak=0,prior=0,fg=0,stable=0,lo=0,hi=0,ls=0,hs=0;
 void add(const Result &x,const Result &b){
  double q=0,q0=0;int k=0,m=0;
  for(int t=0;t<24;t++){
   if(t>=12){q+=x.t[t].quantity;q0+=b.t[t].quantity;wage+=x.t[t].wage;}
   k=x.t[t].quantity<=.9*b.t[t].quantity&&x.t[t].low>=.05*x.t[t].principal?k+1:0;m=max(k,m);
  }
  for(int i=0;i<K;i++){
   if(F[i].q<=2){lo+=x.g[i].units;ls+=b.g[i].units;}
   if(F[i].q==5){hi+=x.g[i].units;hs+=b.g[i].units;}
  }
  bool h=x.peak[0]<3,e=x.peak[1]<3,g=x.peak[2]<3,d=q>=q0*.9;
  n++;c+=q;base+=q0;late+=x.t[23].miss;ever+=x.ever;due+=x.t[23].low/x.t[23].principal;
  levy+=x.levy;ret+=x.amt;act+=x.actual;pool+=x.pool;con+=d;hh+=h;biz+=e;gov+=g;all+=h&&d&&e&&g;dual+=h&&d;
  strict+=q>=q0&&x.worst[0]<1e-7&&x.worst[1]<1e-7&&x.worst[2]<1e-7;
  weak+=q>=.85*q0&&x.peak[0]<6&&x.peak[1]<6&&x.peak[2]<6;
  prior+=m>=3;fg+=x.peak[3]<3;stable+=q>=q0*.95&&x.peak[0]<2&&x.peak[1]<2&&x.peak[2]<2;
 }
 void print(int p,int a,int r){
  printf("%d,%d,%d,%.0f",p,a,r,n);
  for(double v:{100*(c/base-1),100*(lo/ls-1),100*(hi/hs-1),wage/n,late*100/n,ever*100/n,due*100/n,ret/n,act/n,pool/n,con*100/n,hh*100/n,biz*100/n,gov*100/n,all*100/n,dual*100/n,strict*100/n,stable*100/n,weak*100/n,prior*100/n,fg*100/n,levy/n})printf(",%.6f",v);
  puts("");
 }
};
int main(int argc,char **argv){
 load();double hdr[90];assert(fread(hdr,8,90,stdin)==90);
 copy(hdr,hdr+7,initial.begin());for(int i=0;i<23;i++){lender[i]=hdr[7+2*i];borrower[i]=hdr[8+2*i];}
 Packet a[48];Month seq[24];int policy=atoi(argv[1]);
 int ai[]={0,10,30,50,70,90};
 Stats stats[6][101];
 vector<pair<int,int>> tests;for(int l=0;l<6;l++)for(int r=0;r<=100;r+=10)if((l||!r)&&(!policy||r)&&(policy!=6||r==50))tests.push_back({l,r});
 if(argc>2){tests.clear();ifstream f(argv[2]);int p,l,r;while(f>>p>>l>>r)if(p==policy)tests.push_back({l,r});}
 if(tests.empty())return 0;
 for(int id=0;fread(a,sizeof(Packet),48,stdin)==48;id++){
  if(!id)continue;
  for(int i=0;i<24;i++)seq[i]=a[i].m;
  Result b=simulate(seq,id,0.,0,0.);
  for(auto [l,r]:tests){
   Result x=simulate(seq,id,ai[l]/100.,policy,r/100.);
   stats[l][r].add(x,b);
  }
 }
 for(auto [l,r]:tests)stats[l][r].print(policy,ai[l],r);
}
