#!/usr/bin/env python3
"""Fetch standard BMS table metadata only; never follows row URLs or downloads chart/media files."""
from __future__ import annotations
import argparse, concurrent.futures, csv, datetime as dt, hashlib, html, html.parser, io, ipaddress
import json, os, re, socket, sys, tempfile, threading, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
import urllib.robotparser

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'tables' / 'catalog.json'
SOURCE_SUPPLEMENT = ROOT / 'tables' / 'source-supplement.json'
MAX_HTML = 8_000_000
MAX_HEADER = 256_000
MAX_DATA = 16_000_000
TIMEOUT = 18
RETRIES = 2
HOST_INTERVAL = 0.75
MAX_WORKERS = 6
AGENT = 'OpenLR2Web-metadata/1.1 (+https://openlr2web.github.io/)'
MEDIA_SUFFIXES = {'.bms','.bme','.bml','.pms','.zip','.rar','.7z','.mp3','.ogg','.wav','.flac','.mp4','.webm','.mkv','.jpg','.jpeg','.png','.gif','.pdf'}
robots_cache = {}
robots_lock = threading.Lock()
host_times = {}
host_locks = {}
locks_lock = threading.Lock()

class SourceError(RuntimeError): pass
class Restricted(SourceError): pass
class NoStandardHeader(SourceError): pass

def now(): return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
def valid_url(value):
    try: p=urlparse(value or '')
    except Exception: return False
    return p.scheme in ('http','https') and bool(p.hostname) and not p.username and not p.password

def safe_target(value):
    if not valid_url(value): raise SourceError('URL must be credential-free HTTP(S)')
    p=urlparse(value)
    if p.port not in (None,80,443): raise SourceError('nonstandard port rejected')
    if Path(p.path.lower()).suffix in MEDIA_SUFFIXES: raise SourceError('media/chart URL rejected')
    try: addresses={x[4][0] for x in socket.getaddrinfo(p.hostname,p.port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)}
    except OSError as e: raise SourceError('DNS lookup failed: '+str(e))
    if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses): raise SourceError('non-public address rejected')
    return value

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_target(newurl)
        if urlparse(req.full_url).hostname == 'web.archive.org' and urlparse(newurl).hostname != 'web.archive.org':
            raise SourceError('archive replay redirected outside the archive')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

opener=build_opener(SafeRedirect())
def host_lock(host):
    with locks_lock: return host_locks.setdefault(host,threading.Lock())
def pace(url):
    host=urlparse(url).hostname or ''
    with host_lock(host):
        current=time.monotonic(); wait=max(0,HOST_INTERVAL-(current-host_times.get(host,0)))
        if wait: time.sleep(wait)
        host_times[host]=time.monotonic()

def robots_policy(url):
    p=urlparse(url); origin=f'{p.scheme}://{p.netloc}'
    with robots_lock:
        cached=robots_cache.get(origin)
    if cached is None:
        robots_url=urljoin(origin,'/robots.txt')
        parser=urllib.robotparser.RobotFileParser(); parser.set_url(robots_url)
        try:
            raw,status,_,_=request(robots_url,kind='robots',max_bytes=256_000,check_robots=False)
            if status==200: parser.parse(raw.decode('utf-8','replace').splitlines())
            else: parser.parse([])
            cached=(parser,None)
        except SourceError as e:
            # Missing robots is common; only a definite access denial/5xx is treated as a block.
            if 'HTTP 403' in str(e) or 'HTTP 401' in str(e): cached=(None,'robots access denied')
            else: cached=(urllib.robotparser.RobotFileParser(),None); cached[0].parse([])
        with robots_lock: robots_cache[origin]=cached
    parser,error=cached
    if error: raise Restricted(error)
    if parser and not parser.can_fetch(AGENT,url): raise Restricted('robots.txt disallows this URL')

def request(url,kind,max_bytes,etag=None,last_modified=None,check_robots=True):
    safe_target(url)
    if check_robots: robots_policy(url)
    last='request failed'
    for attempt in range(RETRIES+1):
        pace(url)
        headers={'User-Agent':AGENT,'Accept':'text/html,application/json;q=0.9,*/*;q=0.1'}
        if etag: headers['If-None-Match']=etag
        if last_modified: headers['If-Modified-Since']=last_modified
        req=Request(url,headers=headers)
        try:
            with opener.open(req,timeout=TIMEOUT) as res:
                final=safe_target(res.geturl()); status=res.status
                ctype=res.headers.get('Content-Type','').lower()
                if kind in ('html','landing') and not ('text/html' in ctype or 'application/xhtml+xml' in ctype or (kind=='landing' and any(x in ctype for x in ('json','text/plain','application/octet-stream')))): raise SourceError(f'landing response is not HTML/JSON ({ctype or "missing content type"})')
                if kind=='json' and not any(x in ctype for x in ('json','text/plain','application/octet-stream')): raise SourceError(f'JSON response has unexpected content type {ctype}')
                if kind=='csv' and not any(x in ctype for x in ('csv','text/plain')): raise SourceError(f'CSV response has unexpected content type {ctype}')
                size=res.headers.get('Content-Length')
                if size and int(size)>max_bytes: raise SourceError(f'{kind} payload exceeds {max_bytes} byte limit')
                body=res.read(max_bytes+1)
                if len(body)>max_bytes: raise SourceError(f'{kind} payload exceeds {max_bytes} byte limit')
                return body,status,dict(res.headers),final
        except HTTPError as e:
            if e.code==304: return None,304,dict(e.headers),url
            retry_after=e.headers.get('Retry-After')
            if e.code in (429,500,502,503,504) and attempt<RETRIES:
                if retry_after:
                    try:
                        delay=int(retry_after)
                    except ValueError:
                        try:
                            from email.utils import parsedate_to_datetime
                            delay=max(0,int((parsedate_to_datetime(retry_after)-dt.datetime.now(dt.timezone.utc)).total_seconds()))
                        except Exception: raise SourceError(f'HTTP {e.code} with unparseable Retry-After; deferred')
                    if delay>300: raise SourceError(f'HTTP {e.code} rate-limited; Retry-After {delay}s deferred to a later run')
                else: delay=2**attempt
                time.sleep(delay); last=f'HTTP {e.code}'; continue
            if e.code in (401,403): raise Restricted(f'HTTP {e.code} access denied')
            raise SourceError(f'HTTP {e.code}')
        except (URLError,TimeoutError,OSError) as e:
            last=str(e)
            if attempt<RETRIES: time.sleep(2**attempt); continue
    raise SourceError(f'{RETRIES+1} attempts failed: {last}')

class PageParser(html.parser.HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.header=None; self.visible=[]; self.terms=[]; self._skip=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag.lower() in ('script','style'): self._skip+=1
        if tag.lower()=='meta' and a.get('name','').lower()=='bmstable' and a.get('content'): self.header=a['content'].strip()
        if tag.lower()=='a' and a.get('href'): self._href=a['href']; self._anchor=[]
    def handle_endtag(self,tag):
        if tag.lower() in ('script','style') and self._skip: self._skip-=1
        if tag.lower()=='a' and getattr(self,'_href',None):
            label=' '.join(getattr(self,'_anchor',[])); combined=(label+' '+self._href).lower()
            if any(k in combined for k in ('license','licence','terms','利用規約','転載','再配布','copyright')): self.terms.append(self._href)
            self._href=None; self._anchor=[]
    def handle_data(self,data):
        if self._skip: return
        if getattr(self,'_href',None): self._anchor.append(data)
        self.visible.append(data)

def explicit_restriction(text):
    patterns=[r'転載\s*(?:禁止|不可|ご遠慮)',r'再配布\s*(?:禁止|不可|ご遠慮)',r'複製\s*(?:禁止|不可|ご遠慮)',r'無断転載',r'no\s+(?:redistribution|reposting|republication)',r'(?:redistribution|reposting)\s+(?:is\s+)?(?:prohibited|not permitted)']
    return next((p for p in patterns if re.search(p,text,re.I)),None)

def atomic_bytes(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True); fd,tmp=tempfile.mkstemp(prefix='.tmp-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def atomic_json(path,value): atomic_bytes(path,(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
def parse_json(raw):
    try: value=json.loads(raw.decode('utf-8-sig'))
    except Exception as e: raise SourceError('invalid UTF-8 JSON: '+str(e))
    if not isinstance(value,(dict,list)): raise SourceError('table JSON root must be object or array')
    return value

def metadata_reference(base, reference):
    """Resolve metadata inside an archive replay without escaping to a live source."""
    reference=html.unescape(reference.strip())
    p=urlparse(base)
    if p.hostname!='web.archive.org': return urljoin(base,reference)
    capture=re.match(r'^/web/(\d{8,14}(?:[a-z_]+)?)/(https?://.+)$',p.path,re.I)
    if not capture: raise SourceError('archive capture URL is not recognized')
    if reference.startswith('/web/') or urlparse(reference).hostname=='web.archive.org':
        return urljoin(base,reference)
    stamp,original=capture.groups()
    if p.query: original+='?'+p.query
    target=urljoin(original,reference)
    if not valid_url(target): raise SourceError('archive metadata reference is not HTTP(S)')
    return 'https://web.archive.org/web/'+stamp+'/'+target

def verified_chart_data(value):
    """Only synthesize a header for a real set of identifiable chart metadata."""
    if isinstance(value,dict):
        value=next((value[k] for k in ('data','items') if isinstance(value.get(k),list)),None)
    if not isinstance(value,list) or not value: raise NoStandardHeader('direct data is not a nonempty chart list')
    for row in value:
        if not isinstance(row,dict) or not re.fullmatch(r'[0-9a-fA-F]{32}',str(row.get('md5',''))) or row.get('level') in (None,''):
            raise NoStandardHeader('direct data is missing a verified MD5 or level')
    return value

def sheet_chart_data(raw):
    """Read only explicit MD5/level/title/artist columns; never follow row links."""
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    names={str(n).strip().casefold():n for n in (reader.fieldnames or [])}
    def field(*aliases): return next((names[a.casefold()] for a in aliases if a.casefold() in names),None)
    md5=field('md5','md5 hash','bms md5'); level=field('level','難易度','レベル'); title=field('title','曲名','タイトル'); artist=field('artist','アーティスト','作者')
    if not md5 or not level: raise NoStandardHeader('spreadsheet has no explicit MD5/level columns')
    rows=[]
    for row in reader:
        if not any(str(v or '').strip() for v in row.values()): continue
        record={'md5':str(row.get(md5) or '').strip().lower(),'level':str(row.get(level) or '').strip()}
        if title: record['title']=str(row.get(title) or '').strip()
        if artist: record['artist']=str(row.get(artist) or '').strip()
        rows.append(record)
    return verified_chart_data(rows)

def direct_header(table,data_url):
    return {'name':table['name'],'symbol':table.get('symbol') or '', 'data_url':data_url}

def discover(table):
    source=table.get('sourceUrl')
    safe_target(source)
    if table.get('sourceHeaderUrl'): return table['sourceHeaderUrl'],None
    if table.get('sourceKind')=='google-sheet-csv':
        url=table.get('metadataUrl'); safe_target(url)
        if urlparse(source).hostname!='docs.google.com' or urlparse(url).hostname!='docs.google.com': raise SourceError('sheet metadata source must be Google Docs')
        body,status,headers,final=request(url,'csv',MAX_DATA)
        if status!=200 or body is None: raise SourceError('sheet returned no data')
        data=sheet_chart_data(body)
        return None,(final,headers,(json.dumps(data,ensure_ascii=False)+'\n').encode())
    body,status,headers,final=request(source,'landing',MAX_HTML)
    if status!=200 or body is None: raise SourceError('landing page returned no body')
    ctype=headers.get('Content-Type','').lower()
    if any(x in ctype for x in ('json','text/plain','application/octet-stream')):
        direct=parse_json(body)
        if isinstance(direct,dict) and any(k in direct for k in ('data_url','dataUrl')): return final,headers
        data=verified_chart_data(direct)
        return None,(final,headers,(json.dumps(data,ensure_ascii=False)+'\n').encode())
    parser=PageParser(); parser.feed(body.decode('utf-8','replace'))
    restriction=explicit_restriction(' '.join(parser.visible))
    if restriction: raise Restricted('explicit source restriction matched '+restriction)
    for link in parser.terms[:3]:
        terms_url=metadata_reference(final,link)
        try:
            tbody,tstatus,_,_=request(terms_url,'html',MAX_HTML)
            if tstatus==200 and tbody:
                t=PageParser(); t.feed(tbody.decode('utf-8','replace'))
                restriction=explicit_restriction(' '.join(t.visible))
                if restriction: raise Restricted('explicit restriction on linked terms page ('+restriction+')')
        except Restricted: raise
        except SourceError: pass
    if not parser.header: raise NoStandardHeader('no standard bmstable meta reference found')
    header_url=metadata_reference(final,parser.header)
    safe_target(header_url)
    return header_url,headers

def header_data_url(header,header_url):
    if not isinstance(header,dict): raise SourceError('standard header JSON must be an object')
    key=next((k for k in ('data_url','dataUrl') if isinstance(header.get(k),str)),None)
    if not key: raise SourceError('header JSON has no data_url')
    url=metadata_reference(header_url,header[key])
    if not valid_url(url) or Path(urlparse(url).path.lower()).suffix in MEDIA_SUFFIXES: raise SourceError('header data_url is not a public table JSON URL')
    return key,url

def localize_header(header,key,local_data):
    result=dict(header); result[key]=local_data; return result

def render_entry_page(table):
    """Keep the standard BMS metadata reference while providing a safe HTML viewer."""
    ident=html.escape(table['id'],quote=True)
    name=html.escape(str(table.get('displayName') or table.get('name') or table['id']))
    source=html.escape(str(table.get('sourceUrl') or ''),quote=True)
    source_text=html.escape(str(table.get('sourceUrl') or ''))
    status='Archived snapshot' if table.get('mode')=='archive' else 'Weekly mirror'
    symbol=table.get('symbol')
    symbol_html=f'      <p class="symbol">Symbol: {html.escape(str(symbol))}</p>\n' if symbol else ''
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#111513">
  <meta name="bmstable" content="/tables/{ident}/header.json">
  <title>{name} · OpenLR2 Web</title>
  <link rel="stylesheet" href="/assets/site.css">
  <script defer src="/assets/entry.js"></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="top"><div class="wrap top-inner">
    <a class="brand" href="/"><span class="mark" aria-hidden="true"></span>OpenLR2 <span>Web</span></a>
    <nav aria-label="Main"><a href="/">Home</a><a href="/tables/" aria-current="page">Tables</a><a href="/game/">Game</a></nav>
  </div></header>
  <main class="wrap" id="main">
    <section class="page-intro entry-intro">
      <p class="eyebrow">{html.escape(status)}</p>
      <h1>{name}</h1>
{symbol_html}      <p class="lede">Metadata from this table snapshot. Chart files and media are not hosted here.</p>
      <p class="source-credit">Source: <a href="{source}" rel="noopener noreferrer" target="_blank">{source_text}</a></p>
    </section>
    <section class="chart-browser" aria-labelledby="chart-title">
      <h2 id="chart-title">Charts</h2>
      <p id="chart-status" class="catalog-note" role="status" aria-live="polite">Loading table metadata…</p>
      <div class="chart-controls" hidden>
        <div class="search-field"><label for="chart-query">Search charts</label><input id="chart-query" type="search" placeholder="Title, artist, level, or MD5"></div>
        <div><label for="chart-sort">Sort by</label><select id="chart-sort"><option value="title">Title</option><option value="level">Level</option></select></div>
      </div>
      <p id="level-counts" class="level-counts" hidden></p>
      <div class="chart-table-wrap" hidden>
        <table class="chart-table">
          <caption class="visually-hidden">Chart titles, artists, levels, and MD5 checksums</caption>
          <thead><tr><th scope="col">Title</th><th scope="col">Artist</th><th scope="col">Level</th><th scope="col">MD5</th></tr></thead>
          <tbody id="chart-rows"></tbody>
        </table>
      </div>
      <nav class="pagination" aria-label="Chart pages" hidden><button class="button" id="previous-page" type="button">Previous</button><span id="page-status" role="status"></span><button class="button" id="next-page" type="button">Next</button></nav>
    </section>
  </main>
  <footer class="wrap footer"><span>OpenLR2 Web</span><a href="https://github.com/OpenLR2Web/openlr2web.github.io">GitHub</a></footer>
</body>
</html>
'''

def data_shape_ok(data):
    if isinstance(data,list): return True
    if isinstance(data,dict): return any(isinstance(data.get(k),list) for k in ('data','courses','course','items'))
    return False

def fetch_payload(url,cache_etag=None,cache_modified=None):
    return request(url,'json',MAX_HEADER if url.lower().endswith('.json') else MAX_DATA,cache_etag,cache_modified)

def process(table,stamp):
    previous={k:table.get(k) for k in ('status','sourceHeaderUrl','sourceDataUrl','dataSha256','headerSha256','useUrl','headerContentType','dataContentType','redistribution')}
    if table['mode']=='archive' and table.get('archived'): return table['id'],'archived-immutable',False
    if table.get('supersededBy'): return table['id'],'link-only',False
    try:
        header_url,direct=discover(table)
        table['redistribution']='source-page-checked-no-explicit-ban'
        table['sourceHeaderUrl']=header_url
        if header_url is None:
            data_url,dh,db=direct; dfinal=data_url;hfinal=None;hh={};key='data_url'
            header=direct_header(table,data_url)
            hb=(json.dumps(header,ensure_ascii=False)+'\n').encode()
            table['generatedHeader']=True
        else:
            safe_target(header_url)
            header_cache_ok=table.get('sourceHeaderFinalUrl')==header_url
            hb,hs,hh,hfinal=request(header_url,'json',MAX_HEADER,table.get('headerEtag') if header_cache_ok else None,table.get('headerLastModified') if header_cache_ok else None)
            if hs==304:
                snap=table.get('snapshotId')
                old=ROOT/'tables'/table['id']/f'header-source-{snap}.json' if snap else None
                if not old or not old.exists(): hb,hs,hh,hfinal=request(header_url,'json',MAX_HEADER)
                else: hb=old.read_bytes(); hfinal=header_url
            header=parse_json(hb)
            key,data_url=header_data_url(header,hfinal)
            data_cache_ok=table.get('sourceDataFinalUrl')==data_url
            db,ds,dh,dfinal=request(data_url,'json',MAX_DATA,table.get('dataEtag') if data_cache_ok else None,table.get('dataLastModified') if data_cache_ok else None)
            if ds==304:
                oldpath=ROOT/'tables'/table['id']/f'data-{table.get("dataSha256","")[:16]}.json'
                if not table.get('dataSha256') or not oldpath.exists(): db,ds,dh,dfinal=request(data_url,'json',MAX_DATA)
                else: db=oldpath.read_bytes(); dfinal=data_url
            table.pop('generatedHeader',None)
        table['sourceDataUrl']=data_url
        data=parse_json(db)
        if not data_shape_ok(data): raise SourceError('data JSON is not a standard table/course array')
        if not table.get('symbol') and isinstance(header.get('symbol'),str) and header['symbol'].strip():
            table['symbol']=header['symbol'].strip()
            table['displayName']=f'[{table["symbol"]}] {table["name"]}'+(f' ({table["easyName"]})' if table.get('easyName') else '')
        data_hash=hashlib.sha256(db).hexdigest(); header_hash=hashlib.sha256(hb).hexdigest()
        header_ct=hh.get('Content-Type') or table.get('headerContentType')
        data_ct=dh.get('Content-Type') or table.get('dataContentType')
        pair=hashlib.sha256((header_hash+data_hash).encode()).hexdigest()[:16]
        folder=ROOT/'tables'/table['id']; data_name=f'data-{data_hash[:16]}.json'; source_header_name=f'header-source-{pair}.json'
        # Data and source header are immutable versioned files. Publish stable header last so it never points at partial data.
        atomic_bytes(folder/data_name,db)
        atomic_bytes(folder/source_header_name,hb)
        local_header=localize_header(header,key,data_name)
        atomic_json(folder/'header.json',local_header)
        # Keep only the active and immediately previous mirror pair. This bounds
        # weekly hash-addressed growth while retaining a last-good fallback.
        if table['mode']=='mirror':
            old_data=table.get('dataLocalUrl')
            old_snapshot=table.get('snapshotId')
            table['previousDataLocalUrl']=old_data if old_data and old_data!=f'/tables/{table["id"]}/{data_name}' else None
            keep_data={data_name}
            if table['previousDataLocalUrl']:
                keep_data.add(Path(table['previousDataLocalUrl']).name)
            for path in folder.glob('data-*.json'):
                if path.name not in keep_data: path.unlink()
            keep_headers={source_header_name}
            if old_snapshot: keep_headers.add(f'header-source-{old_snapshot}.json')
            for path in folder.glob('header-source-*.json'):
                if path.name not in keep_headers: path.unlink()
        else:
            table['previousDataLocalUrl']=None
        atomic_bytes(folder/'index.html',render_entry_page(table).encode())
        changed=(previous['status']!='available' or table.get('sourceStatus') not in (None,'available') or previous['sourceHeaderUrl']!=header_url or previous['sourceDataUrl']!=data_url or previous['dataSha256']!=data_hash or previous['headerSha256']!=header_hash or previous['useUrl']!=f'/tables/{table["id"]}/' or previous['headerContentType']!=header_ct or previous['dataContentType']!=data_ct or previous['redistribution']!='source-page-checked-no-explicit-ban')
        table.update({'status':'available','lastError':None,'archived':table['mode']=='archive','snapshotId':pair,'dataSha256':data_hash,'headerSha256':header_hash,'dataLocalUrl':f'/tables/{table["id"]}/{data_name}','headerUrlLocal':f'/tables/{table["id"]}/header.json','useUrl':f'/tables/{table["id"]}/','sourceHeaderFinalUrl':hfinal,'sourceDataFinalUrl':dfinal,'headerContentType':header_ct,'dataContentType':data_ct})
        table.pop('sourceStatus',None)
        if changed:
            table.update({'updatedAt':stamp,'lastAttemptAt':stamp,'lastSuccessAt':stamp,'headerEtag':hh.get('ETag') or table.get('headerEtag'),'headerLastModified':hh.get('Last-Modified') or table.get('headerLastModified'),'dataEtag':dh.get('ETag') or table.get('dataEtag'),'dataLastModified':dh.get('Last-Modified') or table.get('dataLastModified')})
        # Explicitly report unused row URLs: nothing in data JSON is dereferenced.
        return table['id'],'available',changed
    except Restricted as e:
        error=str(e); classification='prohibited' if 'explicit' in error else 'robots-blocked' if 'robots' in error else 'access-denied'
        changed=table.get('status')!='restricted' or table.get('lastError')!=error or table.get('redistribution')!=classification
        if changed: table.update({'status':'restricted','sourceStatus':'restricted','lastAttemptAt':stamp,'lastError':error,'redistribution':classification})
        return table['id'],'restricted',changed
    except NoStandardHeader as e:
        error=str(e); classification='source-page-checked-no-explicit-ban'
        status='available' if has_last_good(table) else 'link-only'
        changed=table.get('status')!=status or table.get('sourceStatus')!='link-only' or table.get('lastError')!=error or table.get('redistribution')!=classification
        if changed: table.update({'status':status,'sourceStatus':'link-only','lastAttemptAt':stamp,'lastError':error,'redistribution':classification})
        return table['id'],'link-only',changed
    except Exception as e:
        error=str(e)[:500]; status='available' if has_last_good(table) else 'unavailable'
        changed=table.get('status')!=status or table.get('sourceStatus')!='unavailable' or table.get('lastError')!=error
        if changed: table.update({'status':status,'sourceStatus':'unavailable','lastAttemptAt':stamp,'lastError':error})
        return table['id'],'unavailable',changed

def has_last_good(table):
    if not table.get('lastSuccessAt') or not table.get('dataSha256') or table.get('redistribution') in ('prohibited','robots-blocked','access-denied'):
        return False
    folder=ROOT/'tables'/table['id']
    data=folder/f'data-{table["dataSha256"][:16]}.json'
    return (folder/'header.json').is_file() and data.is_file() and hashlib.sha256(data.read_bytes()).hexdigest()==table['dataSha256']

def diverse_order(tables):
    # Round-robin distinct source hosts in the initial batch so tests cover different platforms.
    first=[]; rest=[]; seen=set()
    for table in tables:
        host=urlparse(table.get('sourceUrl') or '').hostname
        if host not in seen: first.append(table); seen.add(host)
        else: rest.append(table)
    return first+rest

def merge_source_supplement(catalog, path=SOURCE_SUPPLEMENT):
    """Merge durable public metadata sources into the catalog before a sync."""
    if not path.is_file():
        return False
    supplement=json.loads(path.read_text(encoding='utf-8'))
    if supplement.get('schemaVersion') != 1 or not isinstance(supplement.get('tables'),list) or not isinstance(supplement.get('aliases',[]),list):
        raise SourceError('source supplement must use schemaVersion 1, a tables array, and an optional aliases array')
    fields=('name','mode','sourceUrl','sourceHeaderUrl','sourceDataUrl','category','classification','symbol','sourceComment','sourceDate')
    by_id={table['id']:table for table in catalog['tables']}
    changed=False
    for source in supplement['tables']:
        ident=source.get('id','')
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',ident):
            raise SourceError(f'invalid supplement ID: {ident!r}')
        if source.get('mode')!='mirror':
            raise SourceError(f'supplement source {ident} must be a mirror')
        for key in ('sourceUrl','sourceHeaderUrl','sourceDataUrl'):
            if not valid_url(source.get(key)):
                raise SourceError(f'supplement source {ident} has invalid {key}')
        table=by_id.get(ident)
        if table is None:
            table={'id':ident,'status':'link-only','archived':False,'useUrl':f'/tables/{ident}/'}
            catalog['tables'].append(table); by_id[ident]=table; changed=True
        for key in fields:
            if key in source and table.get(key)!=source[key]:
                table[key]=source[key]; changed=True
    for alias in supplement.get('aliases',[]):
        ident=alias.get('id',''); canonical=alias.get('supersededBy','')
        if ident not in by_id or canonical not in by_id or ident==canonical:
            raise SourceError(f'alias must map an existing ID to another existing ID: {ident!r} -> {canonical!r}')
        table=by_id[ident]
        if table.get('supersededBy')!=canonical:
            table['supersededBy']=canonical; changed=True
        if table.get('status')!='link-only':
            table['status']='link-only'; changed=True
    return changed

def sync(catalog,limit=None,workers=MAX_WORKERS,retry_transient=False,only=None):
    stamp=now(); candidates=[t for t in catalog['tables'] if not (t['mode']=='archive' and t.get('archived')) and not t.get('supersededBy') and (only is None or t['id'] in only)]
    if retry_transient:
        markers=('DNS lookup failed','timed out','timeout','payload exceeds')
        candidates=[t for t in candidates if (t.get('sourceStatus') or t.get('status'))=='unavailable' and any(m in (t.get('lastError') or '') for m in markers)]
    candidates=diverse_order(candidates)
    if limit: candidates=candidates[:limit]
    changed=False; results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(process,t,stamp):t for t in candidates}
        for future in concurrent.futures.as_completed(futures):
            ident,status,modified=future.result(); results.append((ident,status)); changed|=modified
            if len(results)%20==0: print(f'processed {len(results)}/{len(candidates)}',flush=True)
    return changed,results

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--catalog',type=Path,default=CATALOG); ap.add_argument('--limit',type=int); ap.add_argument('--workers',type=int,default=MAX_WORKERS); ap.add_argument('--retry-transient',action='store_true'); ap.add_argument('--only',nargs='+',help='Refresh the specified stable table IDs only'); args=ap.parse_args()
    catalog=json.loads(args.catalog.read_text(encoding='utf-8'))
    supplement_changed=merge_source_supplement(catalog, SOURCE_SUPPLEMENT)
    if args.only and not set(args.only)<=set(t['id'] for t in catalog['tables']): ap.error('unknown table ID in --only')
    changed,results=sync(catalog,args.limit,max(1,min(8,args.workers)),args.retry_transient,set(args.only) if args.only else None)
    if changed or supplement_changed: atomic_json(args.catalog,catalog)
    counts={}
    for _,s in results: counts[s]=counts.get(s,0)+1
    print(json.dumps({'processed':len(results),'counts':counts},ensure_ascii=False))
    return 1 if counts.get('unavailable',0) else 0
if __name__=='__main__': raise SystemExit(main())
