#!/usr/bin/python3
"""Pilot-only root installation; preserve DB/config and record reversible changes."""
import hashlib,json,os,pwd,re,shutil,subprocess,time,sys
from urllib.request import HTTPRedirectHandler, Request, build_opener
from cron_plan import rewrite
from pathlib import Path
HERE=Path(__file__).resolve().parent
LIB=Path('/usr/local/lib/sema-ram')
BACKUP=Path('/var/lib/sema-ram-optimization/backup')
FILES=[
 '/etc/sema/ram-optimization.json',
 '/etc/systemd/system/run-sema_ram.mount',
 '/etc/tmpfiles.d/sema-ram.conf',
 '/etc/systemd/system/sema.service.d/90-ram-logging.conf',
 '/etc/systemd/system/sema-device-watchdog.service.d/90-ram-checkpoint.conf',
 '/etc/systemd/journald.conf.d/99-sema-ram.conf',
 '/etc/nginx/sites-available/sema',
 '/etc/cron.d/sema-reboot',
 '/etc/systemd/system/rpi-zram-writeback.service',
 '/etc/systemd/system/rpi-zram-writeback.timer',
 '/etc/rpi/swap.conf.d/99-sema-ram.conf',
]

def run(*args,timeout=90):return subprocess.run(args,check=True,timeout=timeout,capture_output=True,text=True)
def write(path,text,mode=0o644):
 path=Path(path)
 if path.is_symlink():raise RuntimeError('Unsafe pilot configuration path')
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);path.chmod(mode)
def main():
 if os.geteuid()!=0 or not re.fullmatch(r'sema-(?!003$)[0-9]+', Path('/etc/hostname').read_text().strip()):raise SystemExit('RAM mode is not permitted for this device')
 if Path('/etc/sema/ram-optimization.json').exists():raise SystemExit('Pilot already configured; verify or rollback before reinstalling')
 if any(not row.split()[0].startswith('/dev/zram') for row in Path('/proc/swaps').read_text().splitlines()[1:]):raise SystemExit('Disk swap must be reviewed before RAM pilot')
 channel=next((p.read_text().strip() for p in [Path('/etc/sema/update-channel'),Path('/home/jan/.config/sema/update-channel')] if p.exists()),'main')
 if channel not in {'main', 'testing'}:raise SystemExit('Unknown release channel')
 identity=Path('/home/jan/sema/.env');before=hashlib.sha256(identity.read_bytes()).hexdigest()
 # The portal must be ready before local disk collection can be replaced.
 import shlex
 values = {}
 for line in identity.read_text().splitlines():
  key, sep, value = line.partition('=')
  if sep and key.strip() in {'DEVICE_ID', 'PROXY_TOKEN'}:
   values[key.strip()] = ' '.join(shlex.split(value, comments=True))
 hostname = Path('/etc/hostname').read_text().strip()
 if values.get('DEVICE_ID') != hostname or not values.get('PROXY_TOKEN'):
  raise SystemExit('Provisioned identity must match hostname')
 def check_access():
  run('systemctl', 'is-active', '--quiet', 'ssh.service', 'tailscaled.service')
  if not json.loads(run('tailscale', 'status', '--json', timeout=8).stdout).get('Self', {}).get('Online'):
   raise RuntimeError('Tailscale is not online')
 check_access()
 request = Request('https://portal.semaeco.sk/api/device-updates/ram-ready/' + hostname,
                   headers={'X-SEMA-Proxy-Token': values['PROXY_TOKEN']})
 class NoRedirect(HTTPRedirectHandler):
  def redirect_request(self, *args, **kwargs):
   return None
 with build_opener(NoRedirect()).open(request, timeout=8) as response:
  if json.load(response) != {'device_id': hostname, 'ready': True}:
   raise SystemExit('Portal is not ready for RAM telemetry')
 cron_changes={};matches=0
 for path in [Path('/etc/crontab'),*sorted(Path('/etc/cron.d').glob('*'))]:
  if not path.is_file() or path.name.startswith('.'):continue
  old=path.read_text();new,count=rewrite(old,system=True)
  if count:
   matches+=count;cron_changes[str(path)]=new
   if str(path) not in FILES:FILES.append(str(path))
 root_result=subprocess.run(['crontab','-l'],capture_output=True,text=True)
 root_cron_original=None;root_cron_new=None
 if root_result.returncode==0:
  candidate,count=rewrite(root_result.stdout)
  if count:matches+=count;root_cron_original=root_result.stdout;root_cron_new=candidate
 elif root_result.returncode!=1:raise SystemExit('Cannot inspect root cron')
 if matches!=1:raise SystemExit('Expected exactly one known nightly reboot schedule')
 nginx=Path('/etc/nginx/sites-available/sema').read_text()
 if len(re.findall(r'^\s*server\s*\{',nginx,re.M))!=2:raise SystemExit('Unexpected nginx site')
 if '--check' in sys.argv:
  print('RAM_INSTALL_PREFLIGHT_OK known_reboot_jobs=1 root_cron='+str(root_cron_original is not None))
  return
 LIB.mkdir(parents=True,exist_ok=True);LIB.chmod(0o755)
 for name in ('ram_store.py','checkpoint.py','reboot.py','rollback.py','cron_plan.py'):
  shutil.copy2(HERE/name,LIB/name);(LIB/name).chmod(0o644)
 BACKUP.mkdir(parents=True,exist_ok=True);BACKUP.chmod(0o700)
 if (BACKUP/'manifest.json').exists():
  old_manifest=json.loads((BACKUP/'manifest.json').read_text())
  for i,record in enumerate(old_manifest['files']):
   p=Path(record['path'])
   if record['exists']:
    if not p.is_file() or p.is_symlink() or p.read_bytes()!=(BACKUP/str(i)).read_bytes():raise SystemExit('Earlier pilot is not fully restored; preserve backup')
   elif p.exists() or p.is_symlink():raise SystemExit('Earlier pilot configuration remains; preserve backup')
  if old_manifest.get('root_cron_original') is not None and root_result.stdout!=old_manifest['root_cron_original']:raise SystemExit('Earlier root cron was not restored')
  # Retain the original failed-attempt evidence; start a fresh snapshot only
  # after proving every tracked file and root cron have been restored.
  BACKUP.rename(BACKUP.with_name('backup-restored-'+str(time.time_ns())))
  BACKUP.mkdir(mode=0o700)
 records=[]
 for index,name in enumerate(FILES):
  p=Path(name)
  if p.is_symlink():raise SystemExit('Unexpected config symlink: '+name)
  records.append(dict(path=name,exists=p.exists()))
  if p.exists():shutil.copy2(p,BACKUP/str(index))
 rsyslog=subprocess.run(['systemctl','is-active','--quiet','rsyslog.service']).returncode==0
 rsyslog_enabled=subprocess.run(['systemctl','is-enabled','--quiet','rsyslog.service']).returncode==0
 write(BACKUP/'manifest.json',json.dumps(dict(files=records,rsyslog_active=rsyslog,rsyslog_enabled=rsyslog_enabled,root_cron_original=root_cron_original)),0o600)
 try:
  write(FILES[1],'''[Unit]
Description=Bounded SEMA pilot RAM queues
Before=systemd-tmpfiles-setup.service
[Mount]
What=tmpfs
Where=/run/sema_ram
Type=tmpfs
Options=mode=0755,size=24M,nosuid,nodev,noexec
[Install]
WantedBy=local-fs.target
''')
  write(FILES[2],'''d /run/sema_ram/telemetry 0700 jan jan -
d /run/sema_ram/health 0750 root jan -
d /run/sema_ram/acks 0700 jan jan -
''')
  write(FILES[3],'''[Unit]
Requires=run-sema_ram.mount
After=run-sema_ram.mount systemd-tmpfiles-setup.service
[Service]
ExecStart=
ExecStart=/home/jan/sema/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --no-access-log
ExecStopPost=/usr/bin/python3 /usr/local/lib/sema-ram/checkpoint.py --telemetry
TimeoutStopSec=45
''')
  write(FILES[4],'''[Unit]
Requires=run-sema_ram.mount
After=run-sema_ram.mount systemd-tmpfiles-setup.service
[Service]
ExecStopPost=/usr/bin/python3 /usr/local/lib/sema-ram/checkpoint.py --health
TimeoutStopSec=45
''')
  write(FILES[5],'''[Journal]
Storage=volatile
RuntimeMaxUse=8M
RuntimeMaxFileSize=2M
RateLimitIntervalSec=30s
RateLimitBurst=200
''')
  site=re.sub(r'(^\s*server\s*\{)',r'\1\n    access_log off;\n    error_log syslog:server=unix:/dev/log,tag=sema_nginx warn;',nginx,flags=re.M)
  write(FILES[6],site);run('nginx','-t')
  run('systemctl','daemon-reload');run('systemctl','enable','--now','run-sema_ram.mount')
  run('systemd-tmpfiles','--create','/etc/tmpfiles.d/sema-ram.conf')
  # Activate only after a real tmpfs and all required dependencies exist.
  run('/usr/bin/python3','-c',"import sys;sys.path.insert(0,'/usr/local/lib/sema-ram');from ram_store import is_tmpfs;assert is_tmpfs('/run/sema_ram')")
  configdir=Path('/etc/sema');configdir.mkdir(parents=True,exist_ok=True)
  configdir.chmod((configdir.stat().st_mode & 0o777)|0o111)
  write(FILES[0],json.dumps({'enabled':True,'device_id':Path('/etc/hostname').read_text().strip(),'version':1}))
  run('runuser','-u','jan','--','/usr/bin/python3','-c',"import sys;sys.path.insert(0,'/usr/local/lib/sema-ram');from ram_store import enabled;assert enabled()")
  write('/etc/rpi/swap.conf.d/99-sema-ram.conf','[Main]\nMechanism=zram\n')
  run('systemctl','mask','--now','rpi-zram-writeback.service','rpi-zram-writeback.timer')
  run('systemctl','daemon-reload')
  if rsyslog or rsyslog_enabled:run('systemctl','disable','--now','rsyslog.service')
  run('systemctl','restart','systemd-journald.service');run('systemctl','reload','nginx.service')
  run('systemctl','restart','sema-device-watchdog.service');run('systemctl','restart','sema.service')
  run('systemctl','is-active','--quiet','sema.service','sema-device-watchdog.service')
  check_access()
  assert hashlib.sha256(identity.read_bytes()).hexdigest()==before
  # Preserve unrelated root jobs and move only the verified original reboot.
  for name,text in cron_changes.items():write(name,text)
  if root_cron_new is not None:subprocess.run(['crontab','-'],input=root_cron_new,text=True,check=True)
  write(FILES[7],'''# Pilot001: ship data before restart; checkpoint anything unconfirmed.
59 1 * * * root /usr/bin/python3 /usr/local/lib/sema-ram/reboot.py --preflight
0 2 * * * root /usr/bin/python3 /usr/local/lib/sema-ram/reboot.py
''')
  write('/etc/systemd/system/sema-ram-rollback.service','''[Unit]
Description=Restore original SEMA pilot system configuration
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/sema-ram/rollback.py
TimeoutStartSec=180
''');run('systemctl','daemon-reload')
  print('RAM_OPTIMIZATION_INSTALLED ; verify portal ACK and healthy state')
 except Exception:
  subprocess.run(['/usr/bin/python3',str(LIB/'rollback.py')],check=False)
  raise
if __name__=='__main__':main()
