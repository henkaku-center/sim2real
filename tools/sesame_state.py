"""Recoverable local state writes for the exhibition's interrupted power."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time


def atomic_write(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode('utf-8') if isinstance(content, str) else content
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.'+path.name+'.', delete=False) as f:
            temporary = Path(f.name)
            os.fchmod(f.fileno(), 0o600)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def archive(path):
    """Keep damaged bytes privately before recovery changes the working file."""
    target = path.with_name(f'{path.name}.corrupt-{time.time_ns()}')
    atomic_write(target, path.read_bytes())
    return target


def write_json(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=1)
    atomic_write(path, text)
    atomic_write(path.with_name(path.name+'.bak'), text)


def read_json(path):
    backup = path.with_name(path.name+'.bak')
    damaged = False
    for candidate in (path, backup):
        if not candidate.exists():
            continue
        try:
            value = json.loads(candidate.read_bytes())
            if not isinstance(value, dict):
                raise ValueError('State must be a JSON object')
        except (ValueError, UnicodeDecodeError):
            if candidate == path:
                archive(path)
                damaged = True
            continue
        if candidate == backup:
            atomic_write(path, json.dumps(value, ensure_ascii=False, indent=1))
            print(f'(state) restored {path.name} from its last-good backup', file=sys.stderr)
        else:
            # Seed a recovery copy for existing installations before the next outage.
            atomic_write(backup, candidate.read_bytes())
        return value
    if damaged:
        print(f'(state) {path.name} is damaged; original bytes preserved, no valid backup available', file=sys.stderr)
    return {}


def read_jsonl(path):
    if not path.exists():
        return []
    entries, bad = [], 0
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            if not isinstance(entry, dict):
                raise ValueError('Memory entry must be an object')
            entries.append(entry)
        except (ValueError, UnicodeDecodeError):
            bad += 1
    if bad:
        archive(path)
        atomic_write(path, ''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in entries))
        print(f'(state) recovered {len(entries)} memory entries; preserved {bad} damaged lines in archive',
              file=sys.stderr)
    elif path.stat().st_size and not path.read_bytes().endswith(b'\n'):
        # A valid final JSON object may have lost only its separator.
        atomic_write(path, ''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in entries))
    return entries
