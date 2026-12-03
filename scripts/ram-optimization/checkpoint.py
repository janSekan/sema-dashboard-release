#!/usr/bin/python3
"""Shutdown hook: runs as jan for telemetry, root for diagnostics."""
import argparse
from pathlib import Path
from ram_store import Spool,is_tmpfs

def main():
 p=argparse.ArgumentParser();p.add_argument('--telemetry',action='store_true');p.add_argument('--health',action='store_true');a=p.parse_args()
 if a.telemetry==a.health:raise SystemExit('Select one queue')
 kind='telemetry' if a.telemetry else 'health';runtime=Path('/run/sema_ram')/kind/'queue.db'
 if not runtime.exists():return
 if not is_tmpfs(runtime.parent):raise SystemExit('Queue is not in RAM')
 disk=Path('/home/jan/.local/state/sema-ram/telemetry.db') if a.telemetry else Path('/var/lib/sema-device-health/ram-fallback.db')
 q=Spool(runtime,disk,(12 if a.telemetry else 3)*1024**2,require_tmpfs=True)
 result=q.checkpoint();print('RAM_CHECKPOINT_OK',kind,'saved' if result else 'empty')
if __name__=='__main__':main()
