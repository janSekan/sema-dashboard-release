#!/usr/bin/python3
"""Graceful nightly handoff; bounded waits, no forced reset or pump controls."""
import argparse,fcntl,os,subprocess,syslog,urllib.request
import re
from pathlib import Path

def run(*args,timeout=45):subprocess.run(args,timeout=timeout,check=True,stdout=subprocess.DEVNULL)
def preflight():
 token=None
 for line in Path('/home/jan/sema/.env').read_text().splitlines():
  key,sep,value=line.partition('=')
  if sep and key.strip()=='PROXY_TOKEN':token=value.strip().strip('"\'')
 if not token:raise RuntimeError('No proxy identity')
 request=urllib.request.Request('http://127.0.0.1:8000/device-api/sync/flush',data=b'',method='POST',headers={'X-SEMA-Proxy-Token':token})
 with urllib.request.urlopen(request,timeout=8) as response:
  if response.status!=200:raise RuntimeError('Flush failed')

def main():
 p=argparse.ArgumentParser();p.add_argument('--preflight',action='store_true');a=p.parse_args()
 if os.geteuid()!=0 or not re.fullmatch(r'sema-(?!003$)[0-9]+', Path('/etc/hostname').read_text().strip()):raise SystemExit('RAM mode is not permitted for this device')
 if a.preflight:
  try:preflight();print('RAM_PREFLIGHT_FLUSH_OK')
  except Exception:print('RAM_PREFLIGHT_UNAVAILABLE; final shutdown will checkpoint locally')
  return
 fd=os.open('/home/jan/sema/.git/sema-update.lock',os.O_RDWR|os.O_NOFOLLOW)
 try:
  # Skip this scheduled reboot if an update or another maintenance action owns
  # the shared lock. Recovery actions retain their independent entry points.
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:
   syslog.syslog(syslog.LOG_WARNING,'SEMA_RAM_REBOOT_POSTPONED');return
  try:
   try:preflight()
   except Exception:pass
   run('systemctl','stop','sema.service')  # collector.finally + ExecStopPost checkpoint
   run('/usr/bin/python3','/usr/local/lib/sema-ram/checkpoint.py','--health')
   run('systemctl','--no-block','reboot',timeout=10)
  except Exception:
   syslog.syslog(syslog.LOG_ERR,'SEMA_RAM_REBOOT_POSTPONED')
   try:run('systemctl','start','sema.service')
   except Exception:pass
   raise
 finally:os.close(fd)
if __name__=='__main__':main()
