"""Rare durable transitions plus RAM status; no network, credentials or raw logs."""
from contextlib import contextmanager, closing
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4
try:
    import ram_store
except ModuleNotFoundError:
    ram_store = None

OBSERVATIONS = {'backend', 'frontend', 'tailscale', 'peer', 'network', 'wan', 'dns'}
ACTIONS = {'backend', 'nginx', 'wifi', 'tailscale', 'peer', 'reboot'}
NETWORK_CONFIRM_SECONDS = 90
RECOVERY_CONFIRM_SECONDS = 60


class HealthEvents:
    def __init__(self, directory=Path('/var/lib/sema-device-health'), runtime=Path('/run/sema-device-health')):
        self.path = directory/'events.db'
        self.status = runtime/'status.json'
        self.previous = set()
        self.pending = {}
        self.recovering = {}
        self.action_keys = set()
        self.ram = ram_store.queue('health') if ram_store else None
        if self.ram is not None:
            if self.path.is_file():
                with closing(sqlite3.connect(f'file:{self.path}?mode=ro',uri=True)) as old:
                    old.row_factory=sqlite3.Row
                    source=old.execute('SELECT source_id FROM metadata').fetchone()[0]
                    rows=[dict(row) for row in old.execute('SELECT id,ts,kind,severity,details FROM events ORDER BY id')]
                    for row in rows:row['details']=json.loads(row['details'])
                self.ram.import_records(source,'watchdog',rows,'legacy_health_imported')
            with self.ram.connect() as conn:self.previous=set(ram_store.get(conn,'active_components',[])) & OBSERVATIONS
            return
        with self.connect() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS metadata(source_id TEXT NOT NULL)')
            if not conn.execute('SELECT 1 FROM metadata').fetchone():
                conn.execute('INSERT INTO metadata VALUES(?)', (str(uuid4()),))
            conn.execute('''CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL, kind TEXT NOT NULL, severity TEXT NOT NULL, details TEXT NOT NULL)''')
            last = conn.execute("SELECT kind,details FROM events WHERE kind IN ('problem','recovered') ORDER BY id DESC LIMIT 1").fetchone()
            if last:
                try:
                    details = json.loads(last[1])
                    active = details.get('active_components', details.get('components', []) if last[0] == 'problem' else [])
                    self.previous = set(active) & OBSERVATIONS
                except (ValueError, TypeError):
                    pass
        os.chmod(self.path, 0o640)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=0.3)
        conn.execute('PRAGMA journal_mode=DELETE')
        conn.execute('PRAGMA synchronous=FULL')
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def event(self, kind, severity, details):
        self.events([(kind, severity, details)])

    def events(self, records):
        if self.ram is not None:
            self.ram.append_many([('watchdog',dict(ts=time.time(),kind=kind,severity=severity,details=details),int(severity!='info')) for kind,severity,details in records])
            return
        with self.connect() as conn:
            conn.executemany('INSERT INTO events(ts,kind,severity,details) VALUES(?,?,?,?)',
                             [(time.time(), kind, severity, json.dumps(details, sort_keys=True))
                              for kind, severity, details in records])
            conn.execute('DELETE FROM events WHERE id <= (SELECT COALESCE(MAX(id),0)-5000 FROM events)')

    def snapshot(self, observation, mode, paused, now=None):
        observation = {k: v for k, v in observation.items() if k in OBSERVATIONS}
        snapshot = dict(version=1, sampled_at=time.time(), observation=observation, mode=mode, paused=bool(paused))
        if self.ram is not None:snapshot['ram_health']=self.ram.status()
        tmp = self.status.with_suffix('.tmp')
        tmp.write_text(json.dumps(snapshot))
        os.chmod(tmp, 0o640)
        os.replace(tmp, self.status)  # /run is RAM: this is not an SD write.
        if self.ram is not None:
            ram_store.consume_health_ack(self.ram)
            self.ram.tick()
            self.capture_logs(mode)
        if paused:
            self.pending.clear()
            self.recovering.clear()
            return
        now = time.monotonic() if now is None else now
        active = set(self.previous)
        for component in OBSERVATIONS:
            value = observation.get(component)
            failed = value in ('failed', 'needs_operator', 'local_down', 'upstream') or (component == 'wan' and value is False)
            healthy = value is True if component == 'wan' else value == 'ok'
            if failed:
                self.recovering.pop(component, None)
                since = self.pending.setdefault(component, now)
                if component in ('backend', 'frontend') or value == 'needs_operator' or now - since >= NETWORK_CONFIRM_SECONDS:
                    active.add(component)
            else:
                self.pending.pop(component, None)
                if not healthy:
                    self.recovering.pop(component, None)
                elif component in active:
                    since = self.recovering.setdefault(component, now)
                    if now - since >= RECOVERY_CONFIRM_SECONDS:
                        active.remove(component)
                        self.recovering.pop(component, None)
        added, removed = active - self.previous, self.previous - active
        records = []
        for kind, components, severity in (('recovered', removed, 'info'), ('problem', added, 'warning')):
            if components:
                records.append((kind, severity, dict(components=sorted(components), active_components=sorted(active), mode=mode)))
        if records:
            self.events(records)  # Persist both changes atomically; retry on write failure.
            self.previous = active
            if self.ram is not None:
                with self.ram.connect() as conn:ram_store.put(conn,'active_components',sorted(active))
            if not active:
                self.action_keys.clear()

    def capture_logs(self,mode):
        import subprocess
        if time.monotonic()-getattr(self,'last_log_check',-1000)<60:return
        self.last_log_check=time.monotonic()
        try:
            proc=subprocess.Popen(['journalctl','--boot','--priority=warning','--lines=30','--output=json','--no-pager'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            try:
                import selectors
                chunks=[];size=0;deadline=time.monotonic()+3
                os.set_blocking(proc.stdout.fileno(),False)
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout,selectors.EVENT_READ)
                    while size<128*1024 and time.monotonic()<deadline:
                        if not selector.select(max(0,deadline-time.monotonic())):break
                        chunk=os.read(proc.stdout.fileno(),min(16384,128*1024-size))
                        if not chunk:break
                        chunks.append(chunk);size+=len(chunk)
                output=b''.join(chunks)
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
                proc.stdout.close()
            with self.ram.connect() as c:previous=ram_store.get(c,'journal_cursor')
            lines=[]
            for line in output.splitlines():
                try:lines.append(json.loads(line))
                except ValueError:pass
            unseen=[]
            for row in reversed(lines):
                if row.get('__CURSOR')==previous:break
                unseen.append(row)
            counts={}
            for row in unseen:
                message=row.get('MESSAGE','')
                if not isinstance(message,str):continue
                lower=message[:4000].lower();unit=row.get('_SYSTEMD_UNIT','')
                code=None
                if 'sema_ram_reboot_postponed' in lower:code='shutdown_postponed'
                elif any(k in lower for k in ('ext4-fs error','i/o error','buffer i/o','mmc timeout')):code='storage_error'
                elif any(k in lower for k in ('out of memory','oom-kill','killed process')):code='memory_pressure'
                elif 'under-voltage' in lower or 'undervoltage' in lower:code='power_warning'
                elif unit in ('sema.service','tailscaled.service','nginx.service') and any(k in lower for k in ('traceback','failed','fatal','error')):code='service_error'
                if code:counts[code]=counts.get(code,0)+1
            for code,count in counts.items():self.event('system_log','error' if code=='storage_error' else 'warning',dict(mode=mode,code=code,count=count))
            if lines:
                with self.ram.connect() as c:ram_store.put(c,'journal_cursor',lines[-1].get('__CURSOR'))
        except (OSError,ValueError,TypeError,subprocess.TimeoutExpired):pass

    def action(self, action, outcome, mode):
        if action not in ACTIONS:
            return
        key = (action, outcome, mode)
        if mode == 'observe' and key in self.action_keys:
            return
        self.action_keys.add(key)
        self.event('recovery_action', 'warning' if action == 'reboot' else 'info',
                   dict(action=action, outcome=outcome, mode=mode))


class SafeHealthEvents:
    """Storage errors must never prevent the original recovery/watchdog logic."""
    def __init__(self, report):
        self.report = report
        self.store = None
        try:
            self.store = HealthEvents()
        except (OSError, sqlite3.Error):
            report('health_recorder_unavailable')

    def call(self, name, *args):
        if self.store:
            try:
                getattr(self.store, name)(*args)
            except (OSError, sqlite3.Error):
                self.report('health_recorder_write_failed')
