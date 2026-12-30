def oracle():
 xs=[3,5,7,11,13];expected=[]
 for n in [0,1,2,5]:
  for label,indices in [('forward',[(i,j) for i in range(n) for j in range(i+1,n)]),('lower',[(i,j) for j in range(n) for i in range(j)])]:
   rows=[(i,j,xs[i]*xs[j]) for i,j in indices]
   expected.extend(f'{label}-{n},{i},{j},{v}' for i,j,v in rows)
   expected.append(f'{label}-{n},count,{len(rows)},sum,{sum(v for _,_,v in rows)}')
 carried=xs.copy();i=0
 for n in range(2,6):
  while i<n:
   for j in range(i+1,n):carried[i]+=carried[j]
   i+=1
 reset=xs.copy()
 for n in range(2,6):
  for i in range(n):
   for j in range(i+1,n):reset[i]+=reset[j]
 for i in range(5):expected.extend([f'carry,{i},{carried[i]}',f'reset,{i},{reset[i]}'])
 counts=[0,0,0];i=0
 for _ in range(2):
  n=len(counts)
  while i<n:
   for j in range(i+1,n):counts[i]+=1;counts[j]+=1
   i+=1
  counts.extend([0,0])
 expected.append('carry-vec,'+''.join(map(str,counts[:5])))
 expected.extend('unique,'+str(x) for x in dict.fromkeys([3,5,3,7,5,13,13]))
 return ('\n'.join(expected)+'\n').encode()
