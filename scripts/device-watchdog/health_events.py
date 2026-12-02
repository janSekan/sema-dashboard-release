"""Rare durable transitions plus RAM status; no network, credentials or raw logs."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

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
        with self.connect() as conn:
            conn.executemany('INSERT INTO events(ts,kind,severity,details) VALUES(?,?,?,?)',
                             [(time.time(), kind, severity, json.dumps(details, sort_keys=True))
                              for kind, severity, details in records])
            conn.execute('DELETE FROM events WHERE id <= (SELECT COALESCE(MAX(id),0)-5000 FROM events)')

    def snapshot(self, observation, mode, paused, now=None):
        observation = {k: v for k, v in observation.items() if k in OBSERVATIONS}
        snapshot = dict(version=1, sampled_at=time.time(), observation=observation, mode=mode, paused=bool(paused))
        tmp = self.status.with_suffix('.tmp')
        tmp.write_text(json.dumps(snapshot))
        os.chmod(tmp, 0o640)
        os.replace(tmp, self.status)  # /run is RAM: this is not an SD write.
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
            if not active:
                self.action_keys.clear()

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
