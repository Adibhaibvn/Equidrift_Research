"""Deterministic append-only evidence records, with a verified SHA256 chain."""
import hashlib
import json
from dataclasses import asdict,is_dataclass
from datetime import datetime
from pathlib import Path


def _serialize(value):
    if isinstance(value,datetime):
        from .schema import utc
        return utc(value).isoformat()
    if is_dataclass(value):return asdict(value)
    raise TypeError(f'Unsupported record value: {type(value)}')


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False,default=_serialize)


def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


class RecordLog:
    def __init__(self,path=None):
        self.path=Path(path) if path else None
        self.entries=[]
        if self.path and self.path.exists():
            self.entries=[json.loads(x) for x in self.path.read_text().splitlines() if x.strip()]
            self.verify()

    def verify(self):
        prev='0'*64
        for i,e in enumerate(self.entries):
            body={k:v for k,v in e.items() if k!='hash'}
            if e['sequence']!=i or e['previous_hash']!=prev or digest(body)!=e['hash']:
                raise ValueError('Evidence record chain integrity failure')
            prev=e['hash']
        return True

    def append(self,payload):
        payload=json.loads(canonical(payload))  # retain a detached immutable-by-convention snapshot
        body={'sequence':len(self.entries),'previous_hash':self.entries[-1]['hash'] if self.entries else '0'*64,'payload':payload}
        entry={**body,'hash':digest(body)}
        if self.path:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            with self.path.open('a') as stream:stream.write(canonical(entry)+'\n')
        self.entries.append(entry)
        return entry['hash']
