"""Visible dashboard activity, rate-limited in RAM; no SD writes."""
from pathlib import Path
import json,os,tempfile,time
from fastapi import APIRouter,Depends
from auth import get_current_user
from core.proxy_auth import require_trusted_access

router=APIRouter(prefix='/device-api')
ACTIVITY=Path('/dev/shm')/f'sema-dashboard-activity-{os.getuid()}.json'
_last=0.0


def mark_active(now=None):
    global _last
    now=time.time() if now is None else now
    if now-_last<30:return
    fd,name=tempfile.mkstemp(prefix='.sema-activity-',dir=ACTIVITY.parent)
    try:
        with os.fdopen(fd,'w') as out:json.dump(dict(at=now),out)
        os.replace(name,ACTIVITY);_last=now
    finally:Path(name).unlink(missing_ok=True)


@router.post('/update-activity',dependencies=[Depends(require_trusted_access)])
def activity(user=Depends(get_current_user)):
    mark_active()
    return dict(ok=True)
