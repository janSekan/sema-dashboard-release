"""Installation capabilities, independent of pump control settings."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StrictBool
from auth import get_current_user
from core.proxy_auth import require_trusted_access
from db import get_config, set_config

DHW_FIELDS = {'minWaterTemp', 'maxWaterTemp', 'limitWater', 'timeLimitWater'}


def dhw_enabled():
    return str(get_config('dhw_enabled', 'true')).lower() != 'false'


def capabilities():
    return {'dhw_enabled': dhw_enabled()}


class CapabilitiesUpdate(BaseModel):
    dhw_enabled: StrictBool


router = APIRouter(prefix='/device-api', dependencies=[Depends(require_trusted_access)])


@router.get('/capabilities')
def read_capabilities(user=Depends(get_current_user)):
    return capabilities()


@router.put('/capabilities')
def update_capabilities(payload: CapabilitiesUpdate, user=Depends(get_current_user)):
    if user.role not in {'admin', 'superadmin'}:
        raise HTTPException(403, 'Only Admin and Superadmin can configure installation capabilities')
    set_config('dhw_enabled', 'true' if payload.dhw_enabled else 'false')
    return capabilities()
