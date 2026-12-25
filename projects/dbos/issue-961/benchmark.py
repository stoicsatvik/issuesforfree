"""Standalone PostgreSQL microbenchmark; not an integrated DBOS benchmark."""
import json,time,os,random
import psycopg
def run(n,mode):
    with psycopg.connect(os.environ["DATABASE_URL"],autocommit=True) as c:
        c.execute("CREATE TEMP TABLE states(id integer PRIMARY KEY, ready boolean NOT NULL)")
        c.execute("INSERT INTO states SELECT i,false FROM generate_series(1,%s) i",(n,))
        ids=random.Random(42).sample(range(1,n+1),min(10,n))
        c.execute("UPDATE states SET ready=true WHERE id=ANY(%s)",(ids,))
        start=time.perf_counter(); cpu=time.process_time(); queries=0
        if mode=="individual":
            found=set()
            for i in range(1,n+1):
                if c.execute("SELECT ready FROM states WHERE id=%s",(i,)).fetchone()[0]: found.add(i)
                queries+=1
        elif mode=="batch":
            found={i for i,ready in c.execute("SELECT id,ready FROM states WHERE id=ANY(%s)",(list(range(1,n+1)),)) if ready}; queries=1
        else:
            # Oracle-supplied changed IDs isolate routing cost; excludes notification transport.
            registry=set(range(1,n+1))
            relevant=registry.intersection(ids)
            found={i for i,ready in c.execute("SELECT id,ready FROM states WHERE id=ANY(%s)",(list(relevant),)) if ready}; queries=1
        assert found==set(ids)
        return dict(n=n,mode=mode,queries=queries,wall_s=time.perf_counter()-start,client_cpu_s=time.process_time()-cpu,correct=True)
if __name__=="__main__":
    results=[run(n,m) for n in (100,1000,10000) for m in ("individual","batch","indexed_oracle") for _ in range(3)]
    print(json.dumps(results,indent=2))
