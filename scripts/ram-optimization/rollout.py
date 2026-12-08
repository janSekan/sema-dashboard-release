#!/usr/bin/python3
"""Explicit pilot root bridge; materialize code from the exact published commit."""
from pathlib import Path
import re,subprocess,tempfile,sys
FILES={name:'scripts/ram-optimization/'+name for name in ('install.py','checkpoint.py','reboot.py','rollback.py','cron_plan.py','repair_access.py')}
FILES['ram_store.py']='backend/ram_store.py'

def main():
 repo=Path('/home/jan/sema')
 if not re.fullmatch(r'sema-(?!003$)[0-9]+', Path('/etc/hostname').read_text().strip()):raise SystemExit('RAM mode is not permitted for this device')
 commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
 if not re.fullmatch('[a-f0-9]{40}',commit):raise SystemExit('Invalid release')
 stage=Path(tempfile.mkdtemp(prefix='sema-ram-install-',dir='/var/tmp'))
 for name,source in FILES.items():
  (stage/name).write_bytes(subprocess.check_output(['git','-C',str(repo),'show',commit+':'+source]))
 repair='--repair-access' in sys.argv
 name='sema-ram-access-fix.service' if repair else 'sema-ram-preflight.service' if '--check' in sys.argv else 'sema-ram-install.service'
 existing=subprocess.run(['sudo','-n','/usr/bin/systemctl','show',name,'-p','FragmentPath','-p','ActiveState'],capture_output=True,text=True)
 fields=dict(line.split('=',1) for line in existing.stdout.splitlines() if '=' in line)
 fragment=fields.get('FragmentPath','')
 if fragment:
  resolved=str(Path(fragment).resolve())
  if not resolved.startswith('/var/tmp/sema-ram-install-') or Path(resolved).name!=name or fields.get('ActiveState') in ('active','activating','deactivating'):raise SystemExit('Foreign or running installer unit; refusing replacement')
  for args in [('disable','--runtime',name),('reset-failed',name),('daemon-reload',)]:subprocess.run(['sudo','-n','/usr/bin/systemctl',*args],check=True)
 unit=stage/name
 unit.write_text('[Unit]\nDescription=Explicit testing RAM installation\n[Service]\nType=oneshot\nUser=root\nUMask=0077\nExecStart=/usr/bin/python3 '+str(stage/('repair_access.py' if repair else 'install.py'))+(' --check' if '--check' in sys.argv else '')+'\nTimeoutStartSec=240\n')
 # Keep staging after completion for audit; never unlink files during a root job.
 for args in [('link','--runtime',str(unit)),(('start',name) if '--wait' in sys.argv else ('start','--no-block',name))]:
  subprocess.run(['sudo','-n','/usr/bin/systemctl',*args],check=True)
 print('RAM_INSTALL_STARTED',commit)
if __name__=='__main__':main()
