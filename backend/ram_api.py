"""Token-only pilot exchange; registered before the dashboard catch-all."""
import asyncio
from fastapi import APIRouter,Depends,HTTPException,Query,Request
from pydantic import BaseModel,Field
from core.proxy_auth import require_portal_sync
import ram_store

class ExchangeRequest(BaseModel):
    acknowledgements: list[dict]=Field(default_factory=list,max_length=8)
    watchdog_ack: dict | None=None


def create_router(status,collector,device_id,prefix='/device-api/sync'):
    router=APIRouter(prefix=prefix)
    @router.post('/exchange')
    async def exchange(request:Request,body:ExchangeRequest,watchdog_after:int=Query(0,ge=0),watchdog_source:str|None=Query(None,max_length=36),trusted=Depends(require_portal_sync)):
        q=ram_store.queue()
        result=status(request,watchdog_after,watchdog_source)
        if q is None:
            result['ram']={'version':3,'available':False};return result
        try:
            await asyncio.to_thread(q.acknowledge,body.acknowledgements)
            if body.watchdog_ack and request.headers.get('X-SEMA-Proxy-Role')=='superadmin':
                ram_store.write_health_ack(body.watchdog_ack['source'],body.watchdog_ack['last_id'])
            result['ram']=dict(await asyncio.to_thread(q.export),available=True)
        except (ValueError,TypeError,KeyError):raise HTTPException(400,'Invalid RAM acknowledgement')
        return result
    @router.post('/prepare-shutdown')
    async def prepare_shutdown(trusted=Depends(require_portal_sync)):
        await collector.flush(include_latest=True)
        q=ram_store.queue()
        if q is not None:await asyncio.to_thread(q.checkpoint)
        return {'ok':True,'device_id':device_id}
    return router
