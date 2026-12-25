import asyncio, weakref, contextvars
import sqlalchemy as sa
from dbos import _sys_db as mod
original=mod.SystemDatabase.await_workflow_result_async
check=mod.SystemDatabase.check_workflow_result
# Reuse upstream decoder with a per-context row override, not a shared cache.
override=contextvars.ContextVar("research_row",default=None)
read=mod.SystemDatabase._read_workflow_result_row
def read_row(self,wfid):
    item=override.get()
    if item is not None and item[0] is self and item[1]==wfid: return item[2]
    return read(self,wfid)
def batch(db,ids):
    t=db.tables.workflow_status
    with db.poll_limiter,db.engine.begin() as c:
        return {r[0]:r[1:] for r in c.execute(sa.select(t.c.workflow_uuid,t.c.status,t.c.output,t.c.error,t.c.serialization).where(t.c.workflow_uuid.in_(ids)))}
class Broker:
    def __init__(self,db): self.db=db; self.pending=[]; self.task=None
    async def get(self,wfid,missing):
        f=asyncio.get_running_loop().create_future()
        self.pending.append((wfid,missing,f))
        if self.task is None: self.task=asyncio.create_task(self.drain())
        return await f
    async def drain(self):
        try:
            while self.pending:
                items=self.pending[:512]; del self.pending[:512]
                try:
                    rows=await asyncio.to_thread(batch,self.db,list({i for i,m,f in items if not f.cancelled()}))
                    for i,m,f in items:
                        if f.done(): continue
                        token=override.set((self.db,i,rows.get(i)))
                        try: f.set_result(check(self.db,i,fail_if_missing=m))
                        except Exception as e: f.set_exception(e)
                        finally: override.reset(token)
                except Exception:
                    for i,m,f in items:
                        if f.done(): continue
                        try: f.set_result(await asyncio.to_thread(check,self.db,i,fail_if_missing=m))
                        except Exception as e: f.set_exception(e)
        finally: self.task=None
async def await_result(self,workflow_id,polling_interval,*,fail_if_missing=False):
    if self.sharded: return await original(self,workflow_id,polling_interval,fail_if_missing=fail_if_missing)
    loop=asyncio.get_running_loop()
    if not hasattr(self,"_research_brokers"): self._research_brokers=weakref.WeakKeyDictionary()
    broker=self._research_brokers.get(loop)
    if broker is None: broker=Broker(self); self._research_brokers[loop]=broker
    watched=None
    while True:
        result=await broker.get(workflow_id,fail_if_missing)
        if not isinstance(result,mod.NoResult): return result
        if watched is None: watched=await asyncio.to_thread(self._watched,[workflow_id])
        await self._await_status(watched,polling_interval)
def install(engine):
    mod.SystemDatabase._read_workflow_result_row=read_row
    mod.SystemDatabase.await_workflow_result_async=await_result
