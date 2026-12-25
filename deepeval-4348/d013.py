import ctypes,pathlib,random,time,statistics,re,json,itertools
from d4348 import original
from d010 import keyed
lib=ctypes.CDLL(str(pathlib.Path(__file__).with_name('d013.so')))
lib.dedup.argtypes=[ctypes.POINTER(ctypes.c_uint32),ctypes.c_int];lib.dedup.restype=ctypes.c_int
def native(w):
 d={};rev=[];ids=[]
 for x in w:
  if x not in d:d[x]=len(rev);rev.append(x)
  ids.append(d[x])
 if len(d)==len(ids):return list(w)
 a=(ctypes.c_uint32*len(ids))(*ids);n=lib.dedup(a,len(ids));return [rev[a[i]] for i in range(n)]
if __name__=='__main__':
 rng=random.Random(4348);t=time.perf_counter();c=0
 for n in range(15):
  for a in itertools.product(range(2),repeat=n):assert native(a)==original(a);c+=1
 for j in range(67233):
  n=rng.randrange(45);v=rng.choice([2,3,5,20,100]);a=[rng.randrange(v) for _ in range(n)]
  if j%3==0 and n>=4:
   k=rng.randrange(2,n//2+1);s=rng.randrange(n-2*k+1);a[s+k:s+2*k]=a[s:s+k]
  assert native(a)==original(a);c+=1
 print('tests',c,time.perf_counter()-t,flush=True)
 w=re.findall(r'\b\w+\b',pathlib.Path('/usr/share/common-licenses/GPL-3').read_text().lower());rows=[]
 cases=[('GPL',w[:4000]),('injected',w[:1800]+w[1700:1800]+w[1800:3900]),('distinct',list(map(str,range(4000)))),('alternating',['a','b']*2000),('single',['a']*4000)]+[(f'random{v}',[str(rng.randrange(v)) for _ in range(4000)]) for v in [2,5,10,20,50,100]]
 for name,a in cases:
  b=keyed(a);row={'case':name,'removed':len(a)-len(b)}
  for label,f in [('native',native),('keyed',keyed)]:
   ts=[]
   for _ in range(5):
    t=time.perf_counter();out=f(a);ts.append((time.perf_counter()-t)*1000);assert out==b
   row[label]=statistics.median(ts)
  rows.append(row);print(row,flush=True)
 pathlib.Path(__file__).with_name('d013_results.json').write_text(json.dumps({'tests':c,'benchmarks':rows},indent=2))
