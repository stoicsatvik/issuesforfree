import asyncio, os, time, json, uuid
from dbos import DBOS, SetWorkflowID
from sqlalchemy import event
DBOS(config={"name":"dbos-961-integration","system_database_url":os.environ["DATABASE_URL"]})
gate=asyncio.Event()
@DBOS.workflow()
async def work(i):
    await gate.wait()
    return i
async def main():
    DBOS.launch()
    try:
        from dbos._dbos import _get_dbos_instance
        engine=_get_dbos_instance()._sys_db.engine
        counts={"sql":0,"status_reads":0}
        @event.listens_for(engine,"before_cursor_execute")
        def count(conn,cursor,statement,parameters,context,executemany):
            counts["sql"]+=1
            if "select" in statement.lower() and "workflow_status" in statement.lower(): counts["status_reads"]+=1
        handles=[]
        for i in range(100):
            with SetWorkflowID(str(uuid.uuid4())):
                h=await DBOS.start_workflow_async(work,i)
            handles.append(h)
        async def retrieve(h):
            remote=await DBOS.retrieve_workflow_async(h.workflow_id)
            return await remote.get_result()
        tasks=[asyncio.create_task(retrieve(h)) for h in handles]
        await asyncio.sleep(2)
        before=counts.copy()
        start=time.perf_counter()
        await asyncio.sleep(5)
        elapsed=time.perf_counter()-start
        idle={k:counts[k]-before[k] for k in counts}
        gate.set()
        start=time.perf_counter()
        results=await asyncio.wait_for(asyncio.gather(*tasks),60)
        assert results==list(range(100)),results
        print(json.dumps({"waiters":100,"idle_seconds":elapsed,"idle_queries":idle,"completion_seconds":time.perf_counter()-start,"correct":True}))
    finally:
        gate.set()
        DBOS.destroy()
asyncio.run(main())
