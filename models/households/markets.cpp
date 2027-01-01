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
struct Result{MonthResult t[24];Group g[K];double ever=0;int first=0;};
double cut(double x,double a,double b){return max(a,min(b,x));}
Result simulate(const Month* seq,int id,double target,int mode){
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
   for(int j=0;j<3;j++)job.sell(i,limit*(.84+.10*j),w0*x.labor/3);
  }
  // Bid limits per standard labor unit; displaced units replaced by AI.
  for(int j=0;j<4;j++)job.buy(K,(.6*W+.4)*(1.172-.04*j)*(mode==7?.95:1)*(.98+.02*sales),w0*(1-r)*scale/4);
  W=job.trade(W,[&](int,int i,double q,double p){u[i].work+=q;u[i].wage+=q*p;});
  bill[2][3]=other+job.val;bill[2][1]+=fee*ai;
  double recycled=mode==4?.5*max(0.,w0-job.val-fee*ai):0;
  bill[2][3]+=recycled;
  bill[4][3]=bill[5][3]=0;
  for(int i=0;i<K;i++){
   auto &x=F[i];auto &b=h[i];auto &f=u[i];
   f.other+=recycled*x.w;
   double before=w0*x.labor+f.gov+f.other,earned=f.wage+f.gov+f.other;
   double ratio=cut(earned/(before+eps),0,1);
   f.loan=x.pay*loans*(mode==3?1:ratio);
   bill[4][3]+=.6*f.loan;bill[5][3]+=.4*f.loan;
   f.tax=max(0.,tax*x.inc-.1224*(w0*x.labor-f.wage))+b.oldTax;
   double save=earned+f.loan-f.tax-f.due-f.basket*P;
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
   double cap=max(min(basic,avail),avail-f.due);
   double want=f.basket*cut(1+.14*(1-P),.85,1.18);
   double p=(.72*P+.28)*(1.105+.065*min(1.,cover/2)+.10*(draw(id,t,i,4)-.5));
   for(int j=0;j<2;j++){
    double quote=p*(1-.09*j),q=min(.5*want,cap/quote);goods.buy(i,quote,q);cap-=q*quote;
   }
  }
  // Supplier offers respond to unit payroll and AI cost; no posted transaction price.
  double cost=.57+.43*(job.val+fee*ai)/(w0*scale);
  double capacity=desired*(job.qty+ai)/w0*1.04;
  for(int j=0;j<6;j++)goods.sell(K,(.5*P+.5*cost)*(.80+.046*j),capacity/6);
  P=goods.trade(P,[&](int i,int,double q,double p){u[i].buy+=p*q;u[i].units+=q;});
  bill[3].fill(0);
  for(int i=0;i<K;i++){
   auto &f=u[i];
   double cash=h[i].bal+f.wage+f.other+f.gov+f.loan;
   double tx=min(cash,f.tax),sp=min(cash-tx,f.buy),ds=min(f.due,max(0.,cash-tx-sp));
   bill[3][0]+=tx;bill[3][2]+=sp;bill[3][4]+=.6*ds;bill[3][5]+=.4*ds;
   f.available=max(0.,cash-tx-sp-ds-2*(f.basket*P+f.due));budget+=f.available;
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
     double receivable=b.unpaid[j0]+(sender==2?f.wage+f.other:sender==0?f.gov:sender==4?.6*f.loan:.4*f.loan);
     cash+=receivable*fraction[sender];
     if(close)b.unpaid[j0]=receivable*(1-fraction[sender]);
     j0++;
    }
    double tx=min(f.tax,cash);cash-=tx;
    double sp=min(cash,f.buy);cash-=sp;
    double ds=min(f.due,cash);cash-=ds;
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
  out.P=P;out.W=W;out.A=A;out.V=asset.val;out.wage=job.val*fraction[2];out.labor=job.qty;
  sales=.65*sales+.35*(out.amount/desired);
  if(t==23)for(int i=0;i<K;i++)if(late[i])res.ever+=F[i].w;
 }
 return res;
}
struct Packet{Month m;double fixed[18];};
double agg[10][24][24][13]={},groups[10][24][40][5]={};
int fine[]={0,41,42,43,44,56,57,58,59,76,77,78,79,82,84};int levels[]={0,10,20,30,40,45,50,55,60,65,70,75,80,85,90};
const int L=sizeof(levels)/sizeof(int);
int main(int argc,char**argv){
 load();double hdr[90];if(fread(hdr,8,90,stdin)!=90)return 1;
 copy(hdr,hdr+7,initial.begin());for(int i=0;i<23;i++){lender[i]=hdr[7+2*i];borrower[i]=hdr[8+2*i];}
 Packet a[48];Month seq[24];int n=0;
 int mode=atoi(argv[1]);if(mode==9)copy(fine,fine+L,levels);puts("id,mode,share,real,nominal,labor,wageBill,wagePrice,goodsPrice,equityPrice,turnover,ever,endLate,arrears,first,soft,hard,idle,unpaidShare,peakUnpaid");
 for(int id=0;fread(a,sizeof(Packet),48,stdin)==48;id++){
  if(!id)continue;n++;
  for(int i=0;i<24;i++)seq[i]=a[i].m;
  Result baseline;
  for(int l=0;l<L;l++){
   int share=levels[l];Result x=simulate(seq,id,share/100.,mode);
   if(l==0)baseline=x;
   double y[8]={};int run[3]={},trigger[3]={};double worst=1,miss=0;int idle=0;

   for(int t=0;t<24;t++){
    auto &z=x.t[t];int k=0;
    if(t>=12)idle+=z.V<eps;
    double frac=z.quantity/baseline.t[t].quantity,over=z.low/z.principal;
    for(int r=0;r<3;r++){
     run[r]=(frac<=1-.05*(1+r)&&over>=(r==0?.02:r==1?.05:.10))?run[r]+1:0;
     if(run[r]==3&&!trigger[r])trigger[r]=t+1;
    }
    worst=min(frac,worst);miss=max(miss,over);

    for(double v:{z.quantity,z.amount,z.labor,z.wage,z.W,z.P,z.A,z.V,z.miss,z.debt,z.low,z.principal,double(z.V<eps)}){
     agg[mode][l][t][k]+=v;if(t>=12&&k<8)y[k]+=v;k++;
    }
   }
   for(int i=0;i<40;i++){auto &g=x.g[i];int k=0;for(double v:{g.units,g.wages,g.sales,g.liquid,g.late})groups[mode][l][i][k++]+=v;}
   printf("%d,%d,%d",id,mode,share);
   for(int k=0;k<8;k++)printf(",%.7f",y[k]/((k>=4&&k<=6)?12:1));
   printf(",%.7f,%.7f,%.7f,%d,%d,%d,%d,%.7f,%.7f\n",x.ever,x.t[23].miss,x.t[23].low,trigger[1],trigger[0],trigger[2],idle,x.t[23].low/x.t[23].principal,miss);
  }
 }
 char file[128];snprintf(file,128,"monthly%d.csv",mode);auto fp=fopen(file,"w");
 fprintf(fp,"share,month,quantity,paid,hours,payroll,W,P,A,assetVolume,late,service,arrears,due,idle\n");
 for(int l=0;l<L;l++)for(int t=0;t<24;t++){
  fprintf(fp,"%d,%d",levels[l],t+1);
  for(double z:agg[mode][l][t])fprintf(fp,",%.8f",z/n);fprintf(fp,"\n");
 }
 fclose(fp);snprintf(file,128,"cohorts%d.csv",mode);fp=fopen(file,"w");
 fprintf(fp,"share,group,units,payroll,assetsSold,endCash,ever\n");
 for(int l=0;l<L;l++)for(int i=0;i<40;i++){fprintf(fp,"%d,%d",levels[l],i);for(double z:groups[mode][l][i])fprintf(fp,",%.8f",z/n);fprintf(fp,"\n");}
}
