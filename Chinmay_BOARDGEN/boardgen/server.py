"""Local form page. It listens on 127.0.0.1 only and uses nothing from the network."""
import io
import json
import os
import re
import threading
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .build import OutputError, digest, erc, generate, kicad_cli, load, with_claude, write
from . import optimize
from .form import FormError
from .planner import PlanError
from .writer import WriteError

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(os.path.dirname(HERE), 'examples')
STATIC = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}


def zip_bytes(files, name):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, t in files.items():
            i = zipfile.ZipInfo(f'{name}/{n}', (1980, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(i, t)
    return buf.getvalue()


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, kind='application/json', extra=()):
            data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind + ('; charset=utf-8' if kind.startswith('text') or kind.endswith('json') else ''))
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def local(self):
            """Other web sites must not reach this server through the browser."""
            port = self.server.server_address[1]
            hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}
            origin = self.headers.get('Origin')
            return self.headers.get('Host') in hosts and (origin is None or origin in {'http://' + h for h in hosts})

        def do_GET(self):
            if not self.local():
                return self.send(403, {'error': 'only local requests are allowed'})
            path = self.path.split('?')[0]
            if path in STATIC:
                name, kind = STATIC[path]
                with open(os.path.join(HERE, 'web', name), 'rb') as f:
                    return self.send(200, f.read(), kind)
            if path == '/api/setup':
                c = state['cat']
                fns = {k: {**v, 'blocks': [{'name': n, 'here': c.available(n), 'virtual': bool(c.entries[n].get('virtual'))} for n in sorted(c.of(k), key=lambda n: (c.entries[n].get('rank', 5), n))]}
                       for k, v in c.functions.items() if v['section'] != 'Internal'}
                fns['usb_device']['blocks'] = [{'name': n, 'here': c.available(n), 'virtual': True} for n in c.of('usb_port')]
                ex = {}
                for n in sorted(os.listdir(EXAMPLES)) if os.path.isdir(EXAMPLES) else ():
                    if n.endswith('.json'):
                        with open(os.path.join(EXAMPLES, n), encoding='utf-8') as f:
                            ex[n[:-5]] = json.load(f)
                return self.send(200, {'functions': fns, 'sections': [s for s in c.sections if s != 'Internal'], 'examples': ex, 'out': state['out'],
                                       'kicad': bool(kicad_cli()), 'claude': optimize.available(), 'blocks': len(c.lib.blocks),
                                       'ports': {b.name: {'labels': sorted(b.labels), 'supplies': sorted(s for s in b.supplies if s != 'GND')} for b in c.lib.blocks.values()}})
            m = re.fullmatch(r'/result/([0-9a-f]{16})/(report\.html|project\.zip)', path)
            if m and m[1] in state['results']:
                files, name = state['results'][m[1]]
                if m[2] == 'report.html':
                    return self.send(200, files['report.html'], 'text/html')
                return self.send(200, zip_bytes(files, name), 'application/zip', [('Content-Disposition', f'attachment; filename="{name}.zip"')])
            self.send(404, {'error': 'not found'})

        def do_POST(self):
            if not self.local() or not (self.headers.get('Content-Type') or '').startswith('application/json'):
                return self.send(403, {'error': 'only local requests are allowed'})
            try:
                size = int(self.headers.get('Content-Length') or 0)
                if not 0 < size < 1_000_000:
                    return self.send(413, {'error': 'The form is too large'})
                req = json.loads(self.rfile.read(size))
                if self.path not in ('/api/check', '/api/generate') or not isinstance(req, dict):
                    return self.send(404, {'error': 'not found'})
                with state['lock']:
                    state['cat'] = load(state['roots'])          # new blocks are picked up without a restart
                    files, check, project = generate(req.get('form'), state['cat'], with_claude(state['out'], bool(req.get('claude'))) if self.path == '/api/generate' else None)
                    rid = digest(files)[:16]
                    out = {'id': rid, 'name': project.name, 'stats': check['stats'], 'errors': check['errors'], 'warnings': project.plan.warnings,
                           'actions': project.actions, 'blocks': [[i.name, i.block] for i in project.plan.inst.values()]}
                    if self.path == '/api/generate':
                        out['advice'] = {'about': optimize.headline(project.advice), 'proposals': project.advice['proposals']}
                        state['results'][rid] = (files, project.name)
                        while len(state['results']) > 8:
                            del state['results'][next(iter(state['results']))]
                        folder = os.path.join(state['out'], project.name)
                        back = write(files, folder, bool(req.get('replace')))
                        out.update(folder=folder, backup=back)
                        if req.get('erc'):
                            r = erc(folder, project)
                            out['erc'] = None if r is None else {'errors': [list(x) for x in r if x[0] == 'error' and not x[4]], 'open': [list(x) for x in r if x[4]], 'warnings': sum(x[0] == 'warning' for x in r)}
                return self.send(200, out)
            except FormError as x:
                return self.send(422, {'error': 'The form has problems', 'details': x.problems})
            except PlanError as x:
                return self.send(422, {'error': str(x), 'details': x.details})
            except (ValueError, UnicodeDecodeError):
                return self.send(400, {'error': 'The request is not valid JSON'})
            except OutputError as x:
                return self.send(409, {'error': str(x), 'edited': 'choose to replace' in str(x)})
            except (WriteError, OSError) as x:
                return self.send(500, {'error': str(x)})
    return Handler


def make_server(cat, out, port, roots=None):
    state = {'cat': cat, 'out': os.path.abspath(out), 'roots': roots or cat.lib.roots, 'results': {}, 'lock': threading.Lock()}
    return ThreadingHTTPServer(('127.0.0.1', port), make_handler(state))


def serve(cat, out, port=8765, browser=True):
    try:
        srv = make_server(cat, out, port)
    except OSError:
        srv = make_server(cat, out, 0)
    url = f'http://127.0.0.1:{srv.server_address[1]}/'
    print(f'The form is at {url}\nProjects go to {os.path.abspath(out)}\nPress Ctrl+C to stop.', flush=True)
    if browser:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0
