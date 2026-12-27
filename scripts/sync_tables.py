#!/usr/bin/env python3
"""Conservative metadata-only mirror updater for the DARKSABUN table registry."""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, re, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'tables' / 'catalog.json'
MAX_BYTES = 2_000_000
RETRIES = 2
PAUSE_SECONDS = 1.0
AGENT = 'OpenLR2Web-table-metadata/1.0 (+https://openlr2web.github.io/)'

def now(): return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
def valid_source_url(value):
    p = urlparse(value or '')
    return p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password

def fetch_json(url):
    if not valid_source_url(url): raise ValueError('only credential-free HTTPS URLs are allowed')
    origin = urlparse(url).hostname
    last = None
    for attempt in range(RETRIES + 1):
        try:
            request = Request(url, headers={'User-Agent': AGENT, 'Accept':'application/json'})
            with urlopen(request, timeout=20) as response:
                final = urlparse(response.geturl())
                if final.scheme != 'https' or final.hostname != origin or final.username or final.password:
                    raise ValueError('redirect left the declared HTTPS origin')
                content_type = response.headers.get('Content-Type','').lower()
                if 'json' not in content_type: raise ValueError('response is not JSON')
                declared = response.headers.get('Content-Length')
                if declared and int(declared) > MAX_BYTES: raise ValueError('payload exceeds size limit')
                raw = response.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES: raise ValueError('payload exceeds size limit')
            value = json.loads(raw.decode('utf-8'))
            return value, raw
        except Exception as exc:
            last = exc
            if attempt < RETRIES: time.sleep(2 ** attempt)
    raise RuntimeError(f'fetch failed after {RETRIES+1} attempts: {last}')

def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.tmp-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2); stream.write('\n')
            stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)

def header_with_local_data(header, remote_data_url):
    if not isinstance(header, dict): raise ValueError('header must be a JSON object')
    key = 'data_url' if isinstance(header.get('data_url'), str) else 'dataUrl' if isinstance(header.get('dataUrl'), str) else None
    if key is None or header[key] != remote_data_url: raise ValueError('header data reference does not match declared data URL')
    result = dict(header); result[key] = 'data.json'
    return result

def sync(catalog, stamp=None, fetcher=fetch_json):
    stamp = stamp or now(); changed = False; failures = []
    for table in catalog['tables']:
        # Unverified sources remain links. An explicit approval and two verified JSON URLs are required.
        if table.get('redistribution') != 'approved': continue
        if table['mode'] == 'archive' and table.get('archived'): continue
        if not table.get('headerUrl') or not table.get('dataUrl'):
            table['status'] = 'link-only'; table['lastAttemptAt'] = stamp
            table['lastError'] = 'Approved source missing verified header/data JSON URLs.'
            failures.append(table['id']); changed = True; continue
        table['lastAttemptAt'] = stamp
        try:
            header, _ = fetcher(table['headerUrl'])
            data, data_raw = fetcher(table['dataUrl'])
            if not isinstance(data, list): raise ValueError('data JSON must be an array')
            local_header = header_with_local_data(header, table['dataUrl'])
            folder = ROOT / 'tables' / table['id']
            atomic_json(folder / 'data.json', data)
            atomic_json(folder / 'header.json', local_header)
            table['status'] = 'available'; table['updatedAt'] = stamp
            table['lastSuccessAt'] = stamp; table['lastError'] = None
            table['dataSha256'] = hashlib.sha256(data_raw).hexdigest()
            table['headerUrlLocal'] = f'/tables/{table["id"]}/header.json'
            table['useUrl'] = table['headerUrlLocal']
            if table['mode'] == 'archive': table['archived'] = True
            changed = True
        except Exception as exc:
            table['lastError'] = str(exc)
            # Keep previous good state and files; first-time failure stays link-only.
            if table.get('lastSuccessAt') is None: table['status'] = 'link-only'
            failures.append(table['id']); changed = True
        time.sleep(PAUSE_SECONDS)
    return changed, failures

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--catalog',type=Path,default=CATALOG); args=parser.parse_args()
    catalog=json.loads(args.catalog.read_text(encoding='utf-8'))
    changed, failures=sync(catalog)
    if changed: atomic_json(args.catalog,catalog)
    print(f"catalog tables={len(catalog['tables'])}; modified={str(changed).lower()}; failures={len(failures)}")
    if failures: print('failed ids: '+', '.join(failures[:30]),file=sys.stderr)
    return 1 if failures else 0
if __name__ == '__main__': raise SystemExit(main())
