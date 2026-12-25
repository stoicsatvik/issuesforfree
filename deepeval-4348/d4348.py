from collections import defaultdict
from bisect import bisect_left,bisect_right

def original(w):
 a=list(w)
 for k in range(len(a)//2,1,-1):
  s=0
  while s+2*k<=len(a):
   if a[s:s+k]==a[s+k:s+2*k]: del a[s+k:s+2*k]
   else:s+=1
 return a

def indexed(w, adaptive=False):
 a=list(w); ceiling=len(a)//2; start=0
 while ceiling>=2:
  n=len(a); groups=defaultdict(list)
  for i in range(n-1): groups[(a[i],a[i+1])].append(i)
  best=None
  for pos in groups.values():
   if len(pos)<2:continue
   for t,i in enumerate(pos):
    lo=bisect_left(pos,i+2,t+1); hi=bisect_right(pos,i+min(ceiling,(n-i)//2),lo)
    for z in range(hi-1,lo-1,-1):
     k=pos[z]-i
     if best and (k,-i)<= (best[0],-best[1]):break
     if k==ceiling and i<start:continue
     if adaptive and k>=4 and a[i+k-2:i+k]!=a[i+2*k-2:i+2*k]:continue
     if a[i:i+k]==a[i+k:i+2*k]:best=(k,i);break
  if best is None:break
  ceiling,start=best;del a[start+ceiling:start+2*ceiling]
 return a
