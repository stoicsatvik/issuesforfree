"""Experimental unsharded PostgreSQL watcher; reuses test-only trigger."""
import asyncio, os, threading, collections
import psycopg
from dbos import _sys_db as mod
from candidate import install as install_trigger
original=mod._StatusWatcher._poll
register=mod._StatusWatcher.register
unregister=mod._StatusWatcher.unregister
def add(self, workflows):
    w=register(self,workflows)
    if not hasattr(self,"_research_index"): self._research_index=collections.defaultdict(set)
    for key in workflows: self._research_index[key[0]].add(w)
    return w
def remove(self,w):
    for key in w.workflows:
        bucket=self._research_index.get(key[0])
        if bucket is not None:
            bucket.discard(w)
            if not bucket: self._research_index.pop(key[0],None)
    unregister(self,w)
async def poll(self):
    if self._sys_db.sharded: return await original(self)
    loop=asyncio.get_running_loop()
    q=asyncio.Queue()
    stop=threading.Event()
    def listen():
        try:
            with psycopg.connect(os.environ["DATABASE_URL"],autocommit=True) as c:
                c.execute("LISTEN research_completion")
                loop.call_soon_threadsafe(q.put_nowait,None)
                while not stop.is_set():
                    for n in c.notifies(timeout=.2,stop_after=1):
                        loop.call_soon_threadsafe(q.put_nowait,n.payload)
        except Exception:
            if not stop.is_set(): loop.call_soon_threadsafe(q.put_nowait,None)
    threading.Thread(target=listen,daemon=True).start()
    # Preserve original polling fallback deadline, including under continuous traffic.
    deadline=loop.time()+self._interval
    try:
        while self._waiters:
            try: key=await asyncio.wait_for(q.get(),max(0,deadline-loop.time()))
            except asyncio.TimeoutError: key=None
            keys={key}
            if key is not None:
                await asyncio.sleep(.005)
                while not q.empty(): keys.add(q.get_nowait())
            if None in keys or loop.time()>=deadline:
                snapshot=set(self._waiters)
                deadline=loop.time()+self._interval
            else:
                snapshot=set()
                for k in keys: snapshot.update(self._research_index.get(k,()))
            if not snapshot: continue
            workflows={wf for w in snapshot for wf in w.workflows}
            statuses=await asyncio.to_thread(self._read,workflows)
            for w in snapshot:
                if w.should_wake(statuses): self._wake(w)
    finally: stop.set()
def install(engine):
    install_trigger(engine)
    mod._StatusWatcher.register=add
    mod._StatusWatcher.unregister=remove
    mod._StatusWatcher._poll=poll
