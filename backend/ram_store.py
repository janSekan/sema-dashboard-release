"""Bounded tmpfs queue with durable, incremental emergency spill and commit ACKs.

No configuration, account or legacy telemetry database is relocated. A fresh RAM
queue gets a fresh source UUID; restored records retain their original source.
"""
from contextlib import contextmanager, closing
import json, os, socket, sqlite3, stat, time
from pathlib import Path
from uuid import UUID, uuid4

CONFIG = Path('/etc/sema/ram-optimization.json')
BASE = Path('/run/sema_ram')
OFFLINE_AFTER = 120
CHECKPOINT_EVERY = 300
MAX_RECORD_BYTES = 48 * 1024
MAX_BATCH_BYTES = 64 * 1024
ALLOWED_STREAMS = {'measurements', 'events', 'watchdog'}
_queues = {}


def enabled():
    try:
        c = json.loads(CONFIG.read_text())
        return c.get('enabled') is True and c.get('device_id') == socket.gethostname() and c['device_id'] in {'sema-001', 'sema-002'}
    except (OSError, ValueError, TypeError):
        return False


def queue(kind='telemetry'):
    if not enabled(): return None
    if kind not in _queues:
        if kind == 'telemetry':
            args = (BASE/'telemetry/queue.db', Path('/home/jan/.local/state/sema-ram/telemetry.db'), 12 * 1024**2)
        elif kind == 'health':
            args = (BASE/'health/queue.db', Path('/var/lib/sema-device-health/ram-fallback.db'), 3 * 1024**2)
        else: raise ValueError('Unknown RAM queue')
        _queues[kind] = Spool(*args, require_tmpfs=True)
    return _queues[kind]


def is_tmpfs(path):
    path = str(Path(path).resolve())
    matches = []
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left, right = line.split(' - ', 1)
        mount = left.split()[4].replace('\\040', ' ')
        if path == mount or path.startswith(mount.rstrip('/') + '/'):
            matches.append((len(mount), right.split()[0]))
    return bool(matches) and max(matches)[1] == 'tmpfs'


def encode(value): return json.dumps(value, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
    conn.execute('''CREATE TABLE IF NOT EXISTS records(source TEXT NOT NULL,id INTEGER NOT NULL,
        stream TEXT NOT NULL,payload TEXT NOT NULL,priority INTEGER NOT NULL,size INTEGER NOT NULL,
        PRIMARY KEY(source,id))''')
    conn.execute('CREATE INDEX IF NOT EXISTS record_stream ON records(source,stream,id)')


def get(conn, key, default=None):
    row = conn.execute('SELECT value FROM meta WHERE key=?', (key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(conn, key, value):
    conn.execute('INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, encode(value)))


class Spool:
    def __init__(self, path, disk, capacity=12 * 1024**2, require_tmpfs=False, clock=time.monotonic):
        self.path, self.disk = Path(path), Path(disk)
        self.capacity, self.clock = capacity, clock
        if require_tmpfs and not is_tmpfs(self.path.parent):
            raise OSError('RAM queue path is not on tmpfs')
        if not self.path.parent.is_dir(): raise OSError('RAM queue directory missing')
        with self.connect() as c:
            schema(c)
            if not get(c, 'initialized'):
                put(c, 'source', str(uuid4()));put(c, 'sequence', 0)
                put(c, 'ack_clock', self.clock());put(c, 'checkpoint_clock', 0)
                put(c, 'dropped', 0);put(c, 'critical_dropped', 0)
                if self.disk.exists():
                    with closing(sqlite3.connect(f'file:{self.disk}?mode=ro', uri=True, timeout=1)) as old:
                        if old.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                            raise sqlite3.DatabaseError('Emergency queue integrity error')
                        rows = old.execute('SELECT source,id,stream,payload,priority,size FROM records ORDER BY rowid').fetchall()
                        put(c,'restored_losses',get(old,'losses',[]))
                    c.executemany('INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)', rows)
                put(c, 'initialized', True)
            self._bound(c)
        os.chmod(self.path, 0o640 if self.path.parent.name == 'health' else 0o600)

    @contextmanager
    def connect(self):
        if self.path.is_symlink(): raise OSError('Unsafe RAM queue file')
        c = sqlite3.connect(self.path, timeout=2)
        c.execute('PRAGMA busy_timeout=2000');c.execute('PRAGMA journal_mode=MEMORY')
        c.execute('PRAGMA synchronous=OFF');c.execute('PRAGMA temp_store=MEMORY');c.execute('PRAGMA cache_size=-512')
        # Includes record/index/metadata overhead, not just serialized payloads.
        c.execute(f'PRAGMA max_page_count={max(64, self.capacity//4096)}')
        try:
            with c:
                c.execute('BEGIN IMMEDIATE')
                yield c
        finally: c.close()

    def append(self, stream, payload, priority=0):
        return self.append_many([(stream, payload, priority)])

    def append_many(self, records):
        if not records: return
        packed=[]
        for stream, payload, priority in records:
            if stream not in ALLOWED_STREAMS or not isinstance(payload,dict):raise ValueError('Invalid RAM record')
            payload=dict(payload);payload.pop('id',None);data=encode(payload)
            if len(data.encode())+128>min(MAX_RECORD_BYTES,self.capacity//2):raise ValueError('RAM record too large')
            packed.append((stream,data,int(bool(priority)),len(data.encode())+128))
        with self.connect() as c:
            source=get(c,'source');seq=get(c,'sequence',0)
            for stream,data,priority,size in packed:
                # Leave space for index pages and an explicit gap record.
                self._bound(c, incoming=size)
                seq+=1;c.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',(source,seq,stream,data,priority,size))
            put(c,'sequence',seq)
        self.tick(critical=any(r[2] for r in packed))

    def import_records(self, source, stream, records, marker):
        source=str(UUID(source))
        with self.connect() as c:
            if get(c,marker):return
            for row in records:
                payload=dict(row);ident=payload.pop('id');data=encode(payload);size=len(data.encode())+128
                if size>MAX_RECORD_BYTES:continue
                self._bound(c,incoming=size)
                c.execute('INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)',(source,ident,stream,data,1,size))
            put(c,marker,True)

    def _bound(self,c,incoming=0):
        # Conservative payload budget leaves at least half the file for SQLite overhead.
        budget=max(4096,self.capacity//2)
        used=c.execute('SELECT COALESCE(SUM(size),0) FROM records').fetchone()[0]
        dropped=critical=0
        while used+incoming>budget:
            row=c.execute('SELECT source,id,size,priority FROM records ORDER BY priority,rowid LIMIT 1').fetchone()
            if not row:break
            c.execute('DELETE FROM records WHERE source=? AND id=?',row[:2]);used-=row[2];dropped+=1;critical+=row[3]
        if dropped:
            put(c,'dropped',get(c,'dropped',0)+dropped);put(c,'critical_dropped',get(c,'critical_dropped',0)+critical)
            put(c,'last_drop_at',time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))

    def export(self, limit=64, budget=MAX_BATCH_BYTES, stream=None):
        limit=max(1,min(64,limit));budget=max(MAX_RECORD_BYTES+1024,min(MAX_BATCH_BYTES,budget))
        with self.connect() as c:
            query='SELECT source FROM records'+(' WHERE stream=?' if stream else '')+' ORDER BY rowid LIMIT 1'
            first=c.execute(query,(stream,) if stream else ()).fetchone()
            source=first[0] if first else get(c,'source')
            rows=c.execute('SELECT id,stream,payload FROM records WHERE source=?'+(' AND stream=?' if stream else '')+' ORDER BY id LIMIT ?',
                           (source,stream,limit) if stream else (source,limit)).fetchall()
            streams={};size=0
            for ident,name,payload in rows:
                row=dict(json.loads(payload),id=ident);length=len(encode(row).encode())
                if size+length>budget:break
                streams.setdefault(name,[]).append(row);size+=length
            for name,items in streams.items():put(c,'delivered:'+source+':'+name,items[-1]['id'])
            return dict(version=3,source_db_id=source,streams=streams,storage=self._status(c),losses=self._losses(c))

    def acknowledge(self, acknowledgements, allow_read_bridge=False):
        with self.connect() as c:
            for ack in acknowledgements:
                if not isinstance(ack,dict):raise ValueError('Invalid ACK')
                source=str(UUID(ack['source']));stream=ack['stream'];last=ack['last_id']
                if stream not in ALLOWED_STREAMS or type(last) is not int or not 0<=last<2**63:raise ValueError('Invalid ACK range')
                disk_last=last
                delivered=get(c,'delivered:'+source+':'+stream,0)
                if source!=get(c,'source'):
                    # A portal may retain an ACK across a device reboot. Restored
                    # rows keep the old UUID, but their delivery metadata was RAM.
                    # Unknown old UUIDs are harmless stale ACKs, never errors that
                    # could permanently block discovery of the new queue.
                    maximum=c.execute('SELECT COALESCE(MAX(id),0) FROM records WHERE source=? AND stream=?',(source,stream)).fetchone()[0]
                    last=min(last,maximum);delivered=maximum
                elif allow_read_bridge:
                    delivered=c.execute('SELECT COALESCE(MAX(id),0) FROM records WHERE source=? AND stream=?',(source,stream)).fetchone()[0]
                if last>delivered:raise ValueError('ACK exceeds delivered range')
                deleted=c.execute('DELETE FROM records WHERE source=? AND stream=? AND id<=?',(source,stream,last)).rowcount
                if self.disk.exists():
                    with closing(sqlite3.connect(self.disk,timeout=2)) as d:
                        with d:
                            d.execute('PRAGMA synchronous=FULL')
                            d.execute('DELETE FROM records WHERE source=? AND stream=? AND id<=?',(source,stream,disk_last))
                if deleted:put(c,'ack_clock',self.clock())
            if not c.execute('SELECT 1 FROM records LIMIT 1').fetchone():put(c,'ack_clock',self.clock())
            self._remove_empty_disk()

    def _remove_empty_disk(self):
        if not self.disk.exists():return
        with closing(sqlite3.connect(f'file:{self.disk}?mode=ro',uri=True)) as d:
            empty=not d.execute('SELECT 1 FROM records LIMIT 1').fetchone()
        if empty:
            self.disk.unlink();self._sync_directory()

    def _losses(self,c):
        losses=get(c,'restored_losses',[])
        if get(c,'dropped',0):losses=[*losses,dict(source=get(c,'source'),dropped=get(c,'dropped'),critical_dropped=get(c,'critical_dropped',0),ts=get(c,'last_drop_at'))]
        return losses[-32:]

    def _status(self,c):
        n,size=c.execute('SELECT COUNT(*),COALESCE(SUM(size),0) FROM records').fetchone()
        return dict(queue_source=get(c,'source'),pending=n,bytes=size,capacity=self.capacity,dropped=get(c,'dropped',0),
                    critical_dropped=get(c,'critical_dropped',0),fallback=self.disk.exists(),spill_error=get(c,'spill_error',False),
                    unconfirmed_seconds=max(0,self.clock()-get(c,'ack_clock',self.clock())))

    def status(self):
        with self.connect() as c:return self._status(c)

    def tick(self,critical=False):
        with self.connect() as c:
            pending=c.execute('SELECT 1 FROM records LIMIT 1').fetchone()
            now=self.clock()
            if not pending:
                put(c,'ack_clock',now);return
            due=now-get(c,'ack_clock',now)>=OFFLINE_AFTER
            checkpoint=critical or now-get(c,'checkpoint_clock',0)>=CHECKPOINT_EVERY
            first=not self.disk.exists()
        if due and (first or checkpoint):
            try:
                self.checkpoint()
                with self.connect() as c:put(c,'spill_error',False)
            except (OSError,sqlite3.Error):
                # The RAM append already committed: a failed disk spill must not
                # make the caller append the same samples again on its next retry.
                with self.connect() as c:put(c,'spill_error',True)

    def checkpoint(self):
        with self.connect() as c:
            if not c.execute('SELECT 1 FROM records LIMIT 1').fetchone():return False
            self.disk.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            if self.disk.is_symlink():raise OSError('Unsafe emergency queue')
            # Incremental insertion, not a full database copy every five minutes.
            with closing(sqlite3.connect(self.disk,timeout=3)) as d:
                d.execute('PRAGMA journal_mode=DELETE');d.execute('PRAGMA synchronous=FULL')
                d.execute(f'PRAGMA max_page_count={max(64,self.capacity//4096)}')
                with d:
                    schema(d)
                    records=c.execute('SELECT * FROM records ORDER BY rowid').fetchall()
                    active={(r[0],r[1]) for r in records}
                    obsolete=[(src,ident) for src,ident in d.execute('SELECT source,id FROM records') if (src,ident) not in active]
                    # Free obsolete pages BEFORE insertion, within the SAME
                    # durable transaction: a full bounded spool must still be
                    # able to replace its oldest records during a long outage.
                    d.executemany('DELETE FROM records WHERE source=? AND id=?',obsolete)
                    d.executemany('INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)',records)
                    put(d,'losses',self._losses(c))
                    # Respect the same bounded footprint during a long offline interval.
                    used=d.execute('SELECT COALESCE(SUM(size),0) FROM records').fetchone()[0]
                    while used>self.capacity//2:
                        r=d.execute('SELECT source,id,size FROM records ORDER BY priority,rowid LIMIT 1').fetchone()
                        d.execute('DELETE FROM records WHERE source=? AND id=?',r[:2]);used-=r[2]
            os.chmod(self.disk,0o600);self._sync_directory();put(c,'checkpoint_clock',self.clock())
        return True

    def _sync_directory(self):
        fd=os.open(self.disk.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)


def read_health(path=BASE/'health/queue.db',limit=64):
    """The jan API reads root-owned diagnostics but cannot modify the database."""
    with closing(sqlite3.connect(f'file:{path}?mode=ro',uri=True,timeout=.5)) as c:
        first=c.execute("SELECT source FROM records WHERE stream='watchdog' ORDER BY rowid LIMIT 1").fetchone()
        source=first[0] if first else get(c,'source')
        rows=c.execute("SELECT id,payload FROM records WHERE source=? AND stream='watchdog' ORDER BY id LIMIT ?",(source,min(64,limit))).fetchall()
        return source,[dict(json.loads(row),id=ident) for ident,row in rows]


def write_health_ack(source,last):
    source=str(UUID(source))
    with closing(sqlite3.connect(f'file:{BASE / "health/queue.db"}?mode=ro',uri=True)) as c:
        maximum=c.execute("SELECT COALESCE(MAX(id),0) FROM records WHERE source=? AND stream='watchdog'",(source,)).fetchone()[0]
    if type(last) is not int or not 0<=last<2**63:raise ValueError('Invalid health ACK')
    last=min(last,maximum)
    p=BASE/'acks/health.json';tmp=p.with_suffix('.tmp')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:json.dump({'source':source,'stream':'watchdog','last_id':last},f)
    os.replace(tmp,p)


def consume_health_ack(store):
    p=BASE/'acks/health.json'
    try:
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd) as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):return
            data=json.loads(f.read(4096))
        store.acknowledge([data],allow_read_bridge=True)
    except (OSError,ValueError,TypeError,KeyError):pass
