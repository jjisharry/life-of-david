"""Loopback-only licensed reader. No Scripture or keys are logged."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import json, os, re, sqlite3, threading

BIBLE = 'd6e14a625393b4da-01'
API = 'https://rest.api.bible/v1'
ROUTE = re.compile(r'/api/nlt/([1-9][0-9]{0,2})/([0-9])')
KINDS = {'chapters', 'verses', 'passages'}
PARAMETERS = urlencode({'content-type':'text','include-titles':'true',
                        'include-chapter-numbers':'true','include-verse-numbers':'true'})
LIMIT = 4800
CONCURRENT = threading.BoundedSemaphore(4)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kw):
        return None

def allowance(db):
    month = datetime.now(timezone.utc).strftime('%Y-%m')
    with sqlite3.connect(db, timeout=2) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS quota (month TEXT PRIMARY KEY, n INTEGER NOT NULL)')
        conn.execute('INSERT OR IGNORE INTO quota VALUES (?,0)',(month,))
        return conn.execute('UPDATE quota SET n=n+1 WHERE month=? AND n<?',(month,LIMIT)).rowcount == 1

def select_reading(catalog, path):
    m = ROUTE.fullmatch(path)
    if not m:
        return None
    number, pos = m.groups()
    items = catalog.get(number, [])
    return items[int(pos)] if int(pos) < len(items) else None

def provider(key, kind, ident):
    if kind not in KINDS or not re.fullmatch(r'[A-Z0-9]{3}\.[0-9.]+(?:-[A-Z0-9]{3}\.[0-9.]+)?',ident):
        raise ValueError('invalid compiled passage')
    req = Request(f'{API}/bibles/{BIBLE}/{kind}/{ident}?{PARAMETERS}',
                  headers={'api-key':key,'Accept':'application/json'})
    with build_opener(ProxyHandler({}), NoRedirect()).open(req,timeout=8) as response:
        return extract(json.loads(response.read(256*1024)),ident)

def extract(answer, ident):
    data = answer['data']
    token = answer['meta']['fumsToken']
    content, copyright = data['content'],data['copyright']
    if (data['id'] != ident or data['bibleId'] != BIBLE
        or not all(isinstance(v,str) and v.strip() for v in (content,copyright,token))):
        raise ValueError('incomplete response')
    return {'content':content,'copyright':copyright,'fumsToken':token}

class NLTHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, code, value):
        body = json.dumps(value).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Sec-Fetch-Site') in {'cross-site','same-site'}:
            return self.reply(403,{'error':'Use the study site to open this reading.'})
        item = select_reading(self.server.catalog, self.path)
        if item is None:
            return self.reply(404,{'error':'Reading not found.'})
        if not CONCURRENT.acquire(blocking=False):
            return self.reply(429,{'error':'Reader is busy; use the link or try again.'})
        try:
            code, value = 429, {'error':'Monthly budget reached; use the Bible Gateway link.'}
            if allowance(self.server.db):
                code, value = 200, provider(self.server.key,*item)
        except (OSError,ValueError,KeyError,TypeError,sqlite3.Error):
            code, value = 503, {'error':'Reader unavailable; use the Bible Gateway link.'}
        finally:
            CONCURRENT.release()
        try:
            self.reply(code,value)
        except OSError:
            pass

class Server(ThreadingHTTPServer):
    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(10)
        return conn, addr

if __name__ == '__main__':
    with Server(('127.0.0.1',18844),NLTHandler) as server:
        server.key = (Path(os.environ['CREDENTIALS_DIRECTORY'])/'api-key').read_text().strip()
        server.db = Path(os.environ['STATE_DIRECTORY'])/'request-budget.sqlite3'
        server.catalog = json.loads(Path(__file__).with_name('readings.json').read_text())
        server.serve_forever()
