import csv,io,zipfile,collections,sys
z=zipfile.ZipFile(sys.argv[1])
r=[]
fields='WGT INCOME WAGEINC LIQ TPAY DEBT DEQ SSRETINC TRANSFOTHINC BUSSEFARMINC INTDIVINC TOTSPENDNH RENT HOUSES RETQLIQ'.split()
for x in csv.DictReader(io.TextIOWrapper(z.open('SCFP2025.csv'))):
 d={k:max(0,float(x[k])) for k in fields}
 d['spend']=d['TOTSPENDNH']/12+d['RENT']
 d['other']=d['BUSSEFARMINC']+d['INTDIVINC']
 d['trans']=d['SSRETINC']+d['TRANSFOTHINC']
 r.append(d)
assert len(r)==21800
N=sum(x['WGT'] for x in r)
c=0;g=collections.defaultdict(collections.Counter)
for x in sorted(r,key=lambda d:d['INCOME']):
 w=x['WGT'];q=min(5,1+int((c+w/2)*5/N));c+=w
 lo=int(x['LIQ']<3*(x['spend']+x['TPAY']))
 hi=int(x['TPAY']*12>=.2*max(1,x['INCOME']) and x['DEBT']>0)
 eq=int(x['DEQ']>0)
 a=g[q,lo,hi,eq]
 for k,v in x.items():a[k]+=w*v if k!='WGT' else w
 a['count']+=1
rows=[]
for (q,lo,hi,eq),a in sorted(g.items()):
 rows.append([q,lo,hi,eq,a['WGT']/N,a['count'],*[a[k]/a['WGT'] for k in ['INCOME','WAGEINC','spend','LIQ','DEBT','TPAY','DEQ','HOUSES','RETQLIQ','other','trans']]])
with open('groups.csv','w') as f:
 w=csv.writer(f);w.writerow('quintile,thin,highDSR,stocks,weight,records,income,wage,spend,liquid,debt,payment,equity,house,retirement,other,transfer'.split(','));w.writerows(rows)
print(N,len(g),min(x[5] for x in rows))
for q in range(1,6):
 print(q,[round(sum(x[j]*x[4]*5 for x in rows if x[0]==q)) for j in range(6,17)])
