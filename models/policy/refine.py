import csv
R=list(csv.DictReader(open('grid.csv')))
todo=set()
for p in [0,1,2,3,4,5,7]:
 for j,s in enumerate([10,30,50,70,90],1):
  z={int(r['rate']):r for r in R if int(r['ai'])==s and int(r['policy'])==p}
  z[0]=next(r for r in R if int(r['ai'])==s and r['rate']=='0')
  assert len(z)==11
  for metric in ['CH','all']:
   for k in range(0,100,10):
    if (float(z[k][metric])>=50)!=(float(z[k+10][metric])>=50):
     for x in range(k+1,k+10):todo.add((p,j,x))
     break
   for k in range(0,100,10):
    if max(float(z[k][metric]),float(z[k+10][metric]))>=45 and max(float(z[k][metric]),float(z[k+10][metric]))<50:
     todo.add((p,j,k+5))
with open('refine.txt','w') as f:
 for row in sorted(todo):print(*row,file=f)
print(len(todo))
