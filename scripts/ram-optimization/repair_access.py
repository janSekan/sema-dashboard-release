#!/usr/bin/python3
"""Narrow repair for the pilot's public feature flag; no service restart."""
import json,os,stat,subprocess
import re
from pathlib import Path

def main():
 if os.geteuid()!=0 or not re.fullmatch(r'sema-(?!003$)[0-9]+', Path('/etc/hostname').read_text().strip()):raise SystemExit('Wrong pilot')
 parent=Path('/etc/sema');flag=parent/'ram-optimization.json'
 if parent.is_symlink() or flag.is_symlink() or parent.stat().st_uid!=0 or flag.stat().st_uid!=0:raise SystemExit('Unexpected config ownership')
 config=json.loads(flag.read_text())
 if config.get('device_id')!=Path('/etc/hostname').read_text().strip() or config.get('enabled') is not True:raise SystemExit('Pilot is not configured')
 if stat.S_IMODE(flag.stat().st_mode)!=0o644:raise SystemExit('Unexpected public flag mode')
 # Traversal only: private files keep their own restrictive permissions.
 parent.chmod(stat.S_IMODE(parent.stat().st_mode)|0o111)
 subprocess.run(['runuser','-u','jan','--','/usr/bin/python3','-c',"import sys;sys.path.insert(0,'/usr/local/lib/sema-ram');from ram_store import enabled;assert enabled()"],check=True)
 print('RAM_ACCESS_FIXED verified_as=jan')
if __name__=='__main__':main()
