"""Experimental unsharded PostgreSQL adapter; database trigger is test-only."""
import asyncio, os, threading
import psycopg
from dbos import _sys_db as mod
original=mod._StatusWatcher._poll
async def routed(self):
    if self._sys_db.sharded:
        return await original(self)
    loop=asyncio.get_running_loop()
    queue=asyncio.Queue()
    stop=threading.Event()
    def listen():
        try:
            with psycopg.connect(os.environ["DATABASE_URL"],autocommit=True) as c:
                c.execute("LISTEN research_completion")
                loop.call_soon_threadsafe(queue.put_nowait,None)
                while not stop.is_set():
                    for n in c.notifies(timeout=.2,stop_after=1):
                        loop.call_soon_threadsafe(queue.put_nowait,n.payload)
        except Exception:
            if not stop.is_set(): loop.call_soon_threadsafe(queue.put_nowait,None)
    thread=threading.Thread(target=listen,daemon=True)
    thread.start()
    try:
        while self._waiters:
            try: key=await asyncio.wait_for(queue.get(),timeout=5*self._interval)
            except asyncio.TimeoutError: key=None
            snapshot=list(self._waiters)
            if key is not None:
                snapshot=[w for w in snapshot if any(wf[0]==key for wf in w.workflows)]
            if not snapshot: continue
            workflows={wf for w in snapshot for wf in w.workflows}
            statuses=await asyncio.to_thread(self._read,workflows)
            for w in snapshot:
                if w.should_wake(statuses): self._wake(w)
    finally:
        stop.set()
def install(engine):
    with engine.begin() as c:
        c.exec_driver_sql("""CREATE OR REPLACE FUNCTION research_completion_fn() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        IF TG_OP = 'DELETE' THEN PERFORM pg_notify('research_completion',OLD.workflow_uuid::text); RETURN OLD; END IF;
        IF NEW.status IS DISTINCT FROM OLD.status THEN PERFORM pg_notify('research_completion',NEW.workflow_uuid::text); END IF;
        RETURN NEW; END $$""")
        c.exec_driver_sql("""CREATE TRIGGER research_completion_trigger AFTER UPDATE OF status OR DELETE ON dbos.workflow_status FOR EACH ROW EXECUTE FUNCTION research_completion_fn()""")
    mod._StatusWatcher._poll=routed
