from d4348 import indexed
def keyed(a):
 d={};rev=[];ids=[]
 for w in a:
  if w not in d:d[w]=len(rev);rev.append(w)
  ids.append(d[w])
 return [rev[i] for i in indexed(ids,True)]
