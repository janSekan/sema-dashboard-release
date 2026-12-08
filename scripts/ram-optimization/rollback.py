#!/usr/bin/python3
"""Restore only pilot system configuration; pending data and application DB stay."""
import json,os,shutil,subprocess
import re
from pathlib import Path

def ctl(*args):subprocess.run(['systemctl',*args],check=True)
def main():
 if os.geteuid()!=0 or not re.fullmatch(r'sema-(?!003$)[0-9]+', Path('/etc/hostname').read_text().strip()):raise SystemExit('Wrong pilot')
 backup=Path('/var/lib/sema-ram-optimization/backup')
 manifest=json.loads((backup/'manifest.json').read_text())
 # Do not destroy RAM or its disk fallback when disabling this pilot.
 ctl('stop','sema.service');ctl('stop','sema-device-watchdog.service')
 subprocess.run(['runuser','-u','jan','--','/usr/bin/python3','/usr/local/lib/sema-ram/checkpoint.py','--telemetry'],check=True)
 subprocess.run(['/usr/bin/python3','/usr/local/lib/sema-ram/checkpoint.py','--health'],check=True)
 subprocess.run(['systemctl','disable','run-sema_ram.mount'],check=False)
 for index,record in enumerate(manifest['files']):
  dest=Path(record['path']);dest.unlink(missing_ok=True)
  if record['exists']:
   dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(backup/str(index),dest)
 if manifest.get('root_cron_original') is not None:subprocess.run(['crontab','-'],input=manifest['root_cron_original'],text=True,check=True)
 ctl('daemon-reload');ctl('restart','systemd-journald.service')
 subprocess.run(['systemctl','start','rpi-zram-writeback.timer'],check=False)
 subprocess.run(['nginx','-t'],check=True);ctl('reload','nginx.service')
 if manifest.get('rsyslog_enabled'):ctl('enable','rsyslog.service')
 if manifest.get('rsyslog_active'):ctl('start','rsyslog.service')
 ctl('start','sema.service');ctl('start','sema-device-watchdog.service')
 print('RAM_OPTIMIZATION_ROLLBACK_OK pending queues retained')
if __name__=='__main__':main()
