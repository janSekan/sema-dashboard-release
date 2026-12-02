#!/usr/bin/python3
"""Five-minute portal check; immutable approval, shared updater lock, RAM cache/activity."""
from pathlib import Path
import fcntl,json,os,re,ssl,time,urllib.request,urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo
import update_manager as engine

REPO=Path('/home/jan/sema')
CONFIG=Path('/home/jan/.config/sema/automatic-updates.json')
RUNTIME=Path('/run/sema-automatic-updates')
ACTIVITY=RUNTIME/'dashboard-activity.json'
SHA=re.compile(r'[0-9a-f]{40}\Z')


def read(path,default=None):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return default


def configuration(repo=REPO):
    config=read(CONFIG,{})
    import shlex
    values={}
    for line in (repo/'.env').read_text().splitlines():
        key,sep,value=line.removeprefix('export ').partition('=')
        if sep and key.strip() in ('DEVICE_ID','PROXY_TOKEN','FORCE_SETUP_MODE'):
            values[key.strip()]=' '.join(shlex.split(value,comments=True))
    url=config.get('portal_url','https://portal.semaeco.sk').rstrip('/')
    from urllib.parse import urlsplit
    parsed=urlsplit(url)
    if parsed.scheme!='https' or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path:raise ValueError('invalid_portal_url')
    return dict(enabled=config.get('enabled',True) is True,url=url,device_id=values.get('DEVICE_ID',''),token=values.get('PROXY_TOKEN',''),setup=str(values.get('FORCE_SETUP_MODE','false')).lower()=='true')


def guard_ready():
    try:
        if RUNTIME.is_symlink() or not RUNTIME.is_dir() or RUNTIME.stat().st_uid!=os.getuid() or RUNTIME.stat().st_mode&0o077:return False
        if not engine.GUARD.is_file() or engine.GUARD.stat().st_uid!=0:return False
        if engine.GUARD.stat().st_mode&0o022 or engine.GUARD.parent.stat().st_mode&0o022:return False
        engine.GUARD.read_bytes()
        active=engine.ctl('is-active','--quiet','sema-update-recovery.timer').returncode==0
        result=engine.ctl('show','sema-update-recovery.service','-p','Result','--value')
        return active and result.returncode==0 and result.stdout.strip() in (b'success',b'')
    except OSError:return False


def deferred(plan,now=None):
    now=time.time() if now is None else now
    if not 0<=now-plan['server_time']<=1800 or now>=plan['expires_at']:return 'approval_expired'
    local=datetime.fromtimestamp(now,ZoneInfo(plan['timezone']));hour=local.hour
    start,end=plan['start_hour'],plan['end_hour']
    allowed=True if start==end else start<=hour<end if start<end else hour>=start or hour<end
    if not allowed:return 'outside_window'
    activity=read(ACTIVITY)
    if activity:
        age=now-activity.get('at',now)
        if age<0 or age<plan['idle_seconds']:return 'dashboard_in_use'
    return None


def valid(plan,device,channel,now):
    try:
        return (plan['protocol']==1 and plan['device_id']==device and plan['channel']==channel and type(plan['enabled']) is bool
            and (not plan['enabled'] or isinstance(plan['target_sha'],str) and SHA.fullmatch(plan['target_sha']))
            and type(plan['server_time']) in (int,float) and abs(now-plan['server_time'])<300
            and 0<plan['expires_at']-now<=1800 and plan['timezone']=='Europe/Bratislava'
            and type(plan['start_hour']) is int and 0<=plan['start_hour']<=23
            and type(plan['end_hour']) is int and 0<=plan['end_hour']<=23 and plan['idle_seconds']==600)
    except (KeyError,TypeError,ValueError):return False


def exchange(config,report):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    request=urllib.request.Request(config['url']+'/api/device-updates/check',data=json.dumps(report).encode(),headers={'Content-Type':'application/json','X-SEMA-Proxy-Token':config['token']},method='POST')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(request,timeout=10) as response:
        data=response.read(32769)
        if len(data)>32768:raise ValueError('response_too_large')
        return json.loads(data)


def run(repo=REPO):
    config=configuration(repo)
    if not config['enabled'] or config['setup'] or not config['device_id'] or not config['token']:return 0
    RUNTIME.mkdir(mode=0o700,exist_ok=True)
    if RUNTIME.is_symlink() or RUNTIME.stat().st_uid!=os.getuid() or RUNTIME.stat().st_mode&0o077:raise ValueError('unsafe_runtime')
    fd=os.open(RUNTIME/'poll.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        manager=engine.Manager(repo)
        channel=engine.channel();installed=manager.git('rev-parse','HEAD');ready=guard_ready()
        state=read(manager.directory/'automatic-retry.json',{})
        report=dict(device_id=config['device_id'],channel=channel,installed_sha=installed,guard_ready=ready,result=state.get('result','idle'),target_sha=state.get('sha'))
        if state.get('sha')==installed and ready and engine.application_healthy():report['result']='success'
        try:
            plan=exchange(config,report)
            if not valid(plan,config['device_id'],channel,time.time()):raise ValueError('invalid_approval')
            engine.atomic_json(RUNTIME/'approval.json',plan)  # tmpfs, no SD write per poll
        except (ValueError,TypeError,KeyError):return 0
        except (OSError,urllib.error.URLError) as exc:
            if isinstance(exc,urllib.error.HTTPError) and 400<=exc.code<500:return 0
            if isinstance(exc,ssl.SSLError) or isinstance(getattr(exc,'reason',None),ssl.SSLError):return 0
            plan=read(RUNTIME/'approval.json')
            # Network/5xx only: denial, revocation or malformed identity cannot use cache.
            if not plan or not valid_cached(plan,config['device_id'],channel,time.time()):return 0
        if not plan['enabled']:return 0
        target=plan['target_sha']
        if not ready:
            report.update(result='guard_blocked',target_sha=target)
            try:exchange(config,report)
            except Exception:pass
            return 0
        if installed==target:
            if engine.application_healthy():
                report.update(result='success',target_sha=target)
                try:exchange(config,report)
                except Exception:pass
            return 0
        if deferred(plan):
            report.update(result='deferred',target_sha=target)
            try:exchange(config,report)
            except Exception:pass
            return 0
        if state.get('sha')==target and (state.get('attempts',0)>=5 or time.time()<state.get('next_at',0)):return 0
        attempts=state.get('attempts',0) if state.get('sha')==target else 0
        try:
            code=manager.update(channel,expected=target,defer=lambda:deferred(plan))
            result='success' if code==0 else 'rolled_back' if manager.load().get('phase')=='rolled_back' else 'failed'
        except engine.UpdateError as exc:
            if str(exc) in ('update_busy','automatic_deferred'):return 0
            # A fetch/network failure must back off without rolling out another SHA.
            result='retry_wait' if str(exc) in ('git_operation_failed','command_unavailable_or_timeout') else 'guard_blocked' if str(exc).startswith('recovery_') else 'failed'
        attempts+=1
        delay=min(6*3600,300*2**(attempts-1))
        state=dict(sha=target,result=result,attempts=0 if result=='success' else attempts,next_at=time.time()+delay)
        engine.atomic_json(manager.directory/'automatic-retry.json',state)
        report.update(installed_sha=manager.git('rev-parse','HEAD'),result=result,target_sha=target,guard_ready=guard_ready())
        try:exchange(config,report)
        except Exception:pass
        return 0 if result=='success' else 1
    finally:os.close(fd)


def valid_cached(plan,device,channel,now):
    # Cache may be older than one check, but never beyond the portal's half-hour lease.
    check={**plan,'server_time':now}
    return valid(check,device,channel,now) and 0<=now-plan.get('server_time',0)<1800


def reset_network_retries(repo=REPO):
    manager=engine.Manager(repo);fd=manager.lock()
    try:
        state=read(manager.directory/'automatic-retry.json',{})
        if state.get('result')!='retry_wait':raise ValueError('only_network_retries_can_be_reset')
        state.update(attempts=0,next_at=0)
        engine.atomic_json(manager.directory/'automatic-retry.json',state)
    finally:os.close(fd)


if __name__=='__main__':
    import argparse,pwd
    if os.geteuid()==0 or pwd.getpwuid(os.geteuid()).pw_name!='jan':raise SystemExit('Run as jan, never sudo Git')
    parser=argparse.ArgumentParser();parser.add_argument('--reset-network-retries',action='store_true');args=parser.parse_args()
    try:
        if args.reset_network_retries:reset_network_retries();raise SystemExit(0)
        raise SystemExit(run())
    except (OSError,ValueError,engine.UpdateError):
        print('AUTOMATIC_UPDATE_BLOCKED; current version retained',flush=True);raise SystemExit(1)
