#include "local.hpp"
using Cut=array<double,128>;
struct Record{Month m;double fixed[18];};
int fx[18],fy[18],H[4]={1,3,12,24};
Record base[48],actual[48];
struct Trade{int round,edge;double size,rate;};
struct MonthLog{Trade trades[231];int n;V net;} book[24];
void markTrade(int t,int r,int e,double v,double rate){auto &l=book[t];l.trades[l.n++]={r,e,v,rate};}
void markStart(int t,const Account *a){auto &l=book[t];l.n=0;for(int i=0;i<7;i++)l.net[i]=a[i].net;}
int bits[128],sub[128],crossing[23][32];
int dirs[7][7];
void setup(){
 for(int s=1;s<128;s++){bits[s]=__builtin_ctz(s);sub[s]=s&(s-1);}
 for(int e=0;e<23;e++){
  int n=0;for(int s=1;s<128;s++)if(((s>>lender[e])&1)&&!((s>>borrower[e])&1))crossing[e][n++]=s;
  assert(n==32);dirs[lender[e]][borrower[e]]=e+1;
 }
}
Cut cost(V net,const double *caps){
 // Adding j to the subset adds net receipts and all incoming lines,
 // subtracting capacity between j and members of the previous subset.
 double g[7][7]={};
 for(int e=0;e<23;e++){
  int i=lender[e],j=borrower[e];net[j]+=caps[e];g[i][j]+=caps[e];g[j][i]+=caps[e];
 }
 Cut p={};for(int s=1;s<128;s++){
  int j=bits[s];double x=p[sub[s]]+net[j];
  for(int b=sub[s];b;b=sub[b])x-=g[j][bits[b]];
  p[s]=x;
 }
 return p;
}
Cut get(const Record&r){
 V net={};
 for(int i=0;i<18;i++){net[fx[i]]-=r.fixed[i];net[fy[i]]+=r.fixed[i];}
 return cost(net,r.m.cap);
}
void relax(Cut& a){
 for(int b=1;b<128;b*=2)for(int i=0;i<128;i+=2*b)for(int j=i;j<i+b;j++)a[j+b]=min(a[j+b],a[j]);
}
using Four=array<Cut,4>;
using F=array<double,4>;
Four project(int t,bool replay,const Cut* future){
 Cut fc[24];double decay=1;
 for(int j=1;j<24;j++){
  if(replay){fc[j]=future[t+j];continue;}
  decay*=.82;Record m=base[t+j];
  for(int l=0;l<18;l++)m.fixed[l]*=1+decay*(actual[t].fixed[l]/base[t].fixed[l]-1);
  for(int e=0;e<23;e++)m.m.cap[e]*=1+decay*(actual[t].m.cap[e]/base[t].m.cap[e]-1);
  fc[j]=get(m);
 }
 Four z;z[0]=cost(book[t].net,actual[t].m.cap);
 for(int h=1;h<4;h++){
  Cut x={};
  for(int j=H[h]-1;j>=1;j--){
   for(int s=1;s<128;s++)x[s]+=fc[j][s];
   relax(x);
  }
  for(int s=0;s<128;s++)z[h][s]=z[0][s]+x[s];
 }
 return z;
}
F margins(const Four &z){
 F m;
 for(int h=0;h<4;h++)m[h]=*min_element(z[h].begin()+1,z[h].end());
 return m;
}
F sign(F prev,Four &z,int e,double amount){
 for(int h=0;h<4;h++)for(int s:crossing[e]){
  z[h][s]-=amount;prev[h]=min(prev[h],z[h][s]);
 }
 return prev;
}
struct Sum{long long n=0,lower=0,higher=0,cross=0,heal=0;double volume=0,damage=0,gain=0;
 void update(double v,double before,double after){
  n++;volume+=v;lower+=after<before-eps;higher+=after>before+eps;
  damage+=max(0.,before-after);gain+=max(0.,after-before);
  cross+=before>=-eps&&after< -eps;heal+=before< -eps&&after>=-eps;
 }
} agg[2][4][41];
FILE *trace,*locks,*panel;
int sampleId;
void detail(int id,int t,int ix,int r,int e,double v,F p,F q,F a,F b){
 bool crossing=false;
 for(int h=0;h<4;h++)crossing|=(p[h]>=-eps&&q[h]<-eps)||(a[h]>=-eps&&b[h]<-eps);
 if(id>3&&id!=5016&&id!=5035&&id!=sampleId&&!getenv("TRACE_ALL")&&(!crossing||e>=23))return;
 FILE *out=(id<=3||id==5016||id==5035||id==sampleId||getenv("TRACE_ALL"))?trace:locks;
 fprintf(out,"%d,%d,%d,%d,%d,%.7f",id,t+1,ix,r,e,v);
 for(auto x:{p,q,a,b})for(double val:x)fprintf(out,",%.7f",val);
 fprintf(out,"\n");
}
int main(int argc,char**argv){
 double hdr[90];if(fread(hdr,8,90,stdin)!=90)return 1;
 copy(hdr,hdr+7,initial.begin());assert(hdr[53]==18);
 for(int i=0;i<23;i++){lender[i]=hdr[7+2*i];borrower[i]=hdr[8+2*i];}
 for(int i=0;i<18;i++){fx[i]=hdr[54+2*i];fy[i]=hdr[55+2*i];}
 setup();static_assert(sizeof(Record)==90*8);
 if(fread(base,sizeof(Record),48,stdin)!=48)return 1;
 trace=fopen("examples.csv","w");locks=fopen("crossings.csv","w");panel=fopen("panel.csv","w");
 sampleId=argc>1?atoi(argv[1]):-1;
 for(auto f:{trace,locks})fprintf(f,"id,t,serial,round,edge,bn,p1,p3,p12,p24,q1,q3,q12,q24,a1,a3,a12,a24,b1,b3,b12,b24\n");
 fprintf(panel,"id,t,fills,p1,p3,p12,p24,q1,q3,q12,q24,a1,a3,a12,a24,b1,b3,b12,b24\n");
 puts("id,first,system,fin");
 for(int id=0;;id++){
  if(!id)copy(base,base+48,actual);
  else if(fread(actual,sizeof(Record),48,stdin)!=48)break;
  Month seq[24];for(int t=0;t<24;t++)seq[t]=actual[t].m;
  Log l=simulate(id,seq,10,.55,.35,.30,0);
  printf("%d,%d,%d,%d\n",id,l.first,l.system,l.fin);
  Cut future[48];for(int j=0;j<48;j++)future[j]=get(actual[j]);
  for(int t=0;t<24;t++){
   auto z=project(t,false,future),y=project(t,true,future);
   F p=margins(z),a=margins(y),start=p,check=a;
   // Non-discretionary orders form one concurrent batch: leave one out at a time.
   for(int e=0;e<18;e++){
    F pp=p,aa=a;double amt=actual[t].fixed[e];
    for(int h=0;h<4;h++){
     pp[h]=aa[h]=1e15;
     for(int s=1;s<128;s++){
      double change=amt*(((s>>fx[e])&1)-((s>>fy[e])&1));
      pp[h]=min(pp[h],z[h][s]+change);aa[h]=min(aa[h],y[h][s]+change);
     }
     if(id){agg[0][h][e+23].update(amt,pp[h],p[h]);agg[1][h][e+23].update(amt,aa[h],a[h]);}
    }
    detail(id,t,0,0,e+23,amt,pp,p,aa,a);
   }
   for(int j=0;j<book[t].n;j++){
    auto [r,e,amount,rate]=book[t].trades[j];
    F q=sign(p,z,e,amount),b=sign(a,y,e,amount);
    for(int h=0;h<4;h++)if(id){
     agg[0][h][e].update(amount,p[h],q[h]);agg[1][h][e].update(amount,a[h],b[h]);
    }
    detail(id,t,j+1,r,e,amount,p,q,a,b);p=q;a=b;
   }
   fprintf(panel,"%d,%d,%d",id,t+1,book[t].n);
   for(auto &m:{start,p,check,a})for(double v:m)fprintf(panel,",%.6f",v);
   fprintf(panel,"\n");
  }
 }
 FILE *s=fopen("effects.csv","w");fprintf(s,"replay,months,edge,n,volume,lower,higher,cross,heal,damage,gain\n");
 for(int j=0;j<2;j++)for(int h=0;h<4;h++)for(int e=0;e<41;e++){
  auto &u=agg[j][h][e];
  fprintf(s,"%d,%d,%d,%lld,%.5f,%lld,%lld,%lld,%lld,%.6f,%.6f\n",j,H[h],e,u.n,u.volume,u.lower,u.higher,u.cross,u.heal,u.damage,u.gain);
 }
 return 0;
}
