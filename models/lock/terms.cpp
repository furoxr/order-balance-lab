#include "local.hpp"
void markTrade(int,int,int,double,double){}
void markStart(int,const Account*){}
int main(){
 double h[90];if(fread(h,8,90,stdin)!=90)return 1;
 copy(h,h+7,initial.begin());
 for(int i=0;i<23;i++){lender[i]=h[7+2*i];borrower[i]=h[8+2*i];}
 struct Record{Month m;double fixed[18];};Record records[48];Month seq[24];
 puts("id,tenor,offer,scope,first,system,fin");
 for(int id=0;fread(records,sizeof(Record),48,stdin)==48;id++){
  for(int i=0;i<24;i++)seq[i]=records[i].m;
  for(int k=0;k<5;k++){
   tenor=k==0?0:k==4?3:12;offer=k==2?.9:1.;scope=k==3?0:1;
   auto l=simulate(id,seq,10,.55,.35,.30,0);
   printf("%d,%d,%.1f,%d,%d,%d,%d\n",id,tenor,offer,scope,l.first,l.system,l.fin);
  }
 }
}
