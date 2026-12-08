from __future__ import annotations

import argparse
import html
import secrets
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from .input import InputError, read_json
from .orchestration import lab_manifest, run
from .reporting import build_report, render

EXPORTS = {'json': ('application/json', 'report.json'), 'sarif': ('application/json', 'report.sarif'),
           'junit': ('application/xml', 'report.xml'), 'html': ('text/html', 'report.html')}
ENGINES = ('all', 'authn', 'semantic', 'mutation')
THEMES = ('system', 'light', 'dark')
CSP = "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
CSS = '''*{box-sizing:border-box}html{color-scheme:light dark}body{--bg:#f2f5fa;--panel:#fff;--text:#142033;--muted:#475569;--line:#d5dce7;--accent:#134eaf;--bad:#a11c31;--good:#146c43;margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,sans-serif}body.dark{color-scheme:dark;--bg:#101827;--panel:#192538;--text:#eef4ff;--muted:#b0bfd4;--line:#35465d;--accent:#a0c5ff;--bad:#ffacb8;--good:#8ce3b2}body.light{color-scheme:light}@media(prefers-color-scheme:dark){body.system{--bg:#101827;--panel:#192538;--text:#eef4ff;--muted:#b0bfd4;--line:#35465d;--accent:#a0c5ff;--bad:#ffacb8;--good:#8ce3b2}}header{border-bottom:1px solid var(--line);background:var(--panel);padding:1rem max(1rem,calc((100% - 1160px)/2));display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:1rem}nav{display:flex;gap:1rem;flex-wrap:wrap}main{max-width:1200px;margin:auto;padding:1.5rem 1.25rem 3rem}h1{font-size:clamp(1.7rem,4vw,2.5rem);margin:.25rem 0}h2{font-size:1.2rem;margin:0 0 1rem}p{margin:.5rem 0}a{color:var(--accent)}.muted{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:1rem;margin:1rem 0}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:1rem;margin:1rem 0;min-width:0}.grid .panel{margin:0}.number{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.status{font-weight:700}.bad{color:var(--bad)}.good{color:var(--good)}form{display:flex;flex-wrap:wrap;align-items:end;gap:.75rem}label{display:grid;gap:.2rem;min-width:0}input,select,button{font:inherit;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--text);padding:.55rem;max-width:100%}button{color:var(--accent);font-weight:650;cursor:pointer}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:.65rem;border-bottom:1px solid var(--line);vertical-align:top}code{overflow-wrap:anywhere;word-break:break-word}summary{cursor:pointer;font-weight:650}details{margin:.6rem 0}dl{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:.5rem}dd{margin:0;overflow-wrap:anywhere}.skip{position:absolute;left:-10000px}.skip:focus{left:1rem;top:1rem;background:var(--panel);padding:.5rem;z-index:1}@media(max-width:520px){main{padding:.8rem}form label{width:100%}dl{grid-template-columns:1fr}dd{margin-bottom:.5rem}}'''


def esc(value):
    return html.escape(str(value), quote=True)


def options(values, selected):
    return ''.join(f'<option value="{esc(v)}"' + (' selected' if v == selected else '') + f'>{esc(v)}</option>' for v in values)


def filters(query):
    try:
        args = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=5)
    except ValueError as exc:
        raise InputError('invalid_dashboard_query') from exc
    if set(args) - {'engine', 'q', 'sort', 'theme', 'status'} or any(len(v) != 1 for v in args.values()):
        raise InputError('invalid_dashboard_query')
    values = {k: args.get(k, [v])[0] for k, v in {'engine': 'all', 'q': '', 'sort': 'engine', 'theme': 'system', 'status': 'all'}.items()}
    if (values['engine'] not in ENGINES or values['theme'] not in THEMES or values['sort'] not in ('engine', 'reason', 'id')
            or values['status'] not in ('all', 'pass', 'fail') or len(values['q']) > 80 or not values['q'].isascii()):
        raise InputError('invalid_dashboard_query')
    return values


def page(model, root, selected):
    s = model['summary']
    cards = ''.join(f'<div class="panel"><div class="muted">{esc(label)}</div><div class="number">{value}</div></div>' for label, value in
                    (('Cases', s['cases']), ('Passed', s['passed_cases']), ('Failed', s['failed_cases']), ('Findings', s['findings']), ('Blocking gates', s['blocking_gates'])))
    engine, q = selected['engine'], selected['q'].lower()
    visible = [f for f in model['findings'] if (engine == 'all' or f['engine'] == engine) and
               (not q or q in ' '.join([f['reason'], f['id'], f['case_key'], *f['owasp_context']]).lower())]
    visible.sort(key=lambda f: (f[selected['sort']], f['id']))
    rows = ''.join(f'<tr><td>{esc(f["engine"])}</td><td>{esc(f["reason"])}</td><td>{esc(", ".join(f["owasp_context"]) or "Not mapped")}</td><td>Unassessed</td><td><code>{esc(f["id"])}</code></td></tr>' for f in visible)
    controls = []
    for job in model['jobs']:
        if engine != 'all' and job['engine'] != engine:
            continue
        cases = job['cases']
        chosen = [c for c in cases if selected['status'] == 'all' or c['passed'] == (selected['status'] == 'pass')]
        details = ''.join(f'<tr><td><code>{esc(c["case_key"])}</code></td><td>{"PASS" if c["passed"] else "FAIL"}</td><td>{esc(", ".join(c["reasons"]))}</td></tr>' for c in chosen)
        controls.append(f'<details><summary>{esc(job["engine"])} · {sum(c["passed"] for c in cases)}/{len(cases)} passed · {"controls complete" if job["complete_controls"] else "controls incomplete"}</summary><div class="scroll" tabindex="0" aria-label="Case results"><table><thead><tr><th>Case key</th><th>Result</th><th>Reasons</th></tr></thead><tbody>{details}</tbody></table></div></details>')
    gates = ''.join(f'<li>{esc(g["code"])} — <code>{esc(g["subject"])}</code></li>' for g in model['gates']) or '<li>No blocking gates</li>'
    delta = model['comparison']
    comparison = '<p>No baseline supplied.</p>' if delta is None else '<dl>' + ''.join(f'<dt>{esc(k.replace("_", " "))}</dt><dd><code>{esc(v)}</code></dd>' for k,v in delta.items()) + '</dl>'
    exports = ' · '.join(f'<a href="{esc(root)}/export/{fmt}">{esc(fmt.upper())}</a>' for fmt in EXPORTS)
    selects = ''.join(f'<label>{esc(label)}<select name="{key}">{options(vals, selected[key])}</select></label>' for label,key,vals in
                      (('Engine','engine',ENGINES),('Sort findings','sort',('engine','reason','id')),('Case status','status',('all','pass','fail')),('Theme','theme',THEMES)))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>AuthZProof | Local workspace</title><style>{CSS}</style></head><body class="{esc(selected["theme"])}"><a class="skip" href="#main">Skip to content</a>'
            '<header><strong>AuthZProof / Local workspace</strong><nav aria-label="Workspace"><a href="#coverage">Coverage</a><a href="#findings">Findings</a><a href="#baseline">Baseline</a><a href="#evidence">Evidence</a><a href="#exports">Exports</a></nav></header>'
            f'<main id="main"><p class="muted">LOCAL · SYNTHETIC · READ ONLY</p><h1>Authorization overview</h1><p class="status {"good" if model["passed"] else "bad"}">{"PASS" if model["passed"] else "BLOCKED"}</p><p>{esc(model["limitation"])}</p><div class="grid">{cards}</div>'
            f'<section class="panel" aria-label="Filters"><form action="{esc(root)}/" method="get">{selects}<label>Search findings<input name="q" maxlength="80" value="{esc(selected["q"])}"></label><button type="submit">Apply filters</button><a href="{esc(root)}/?{esc(urlencode({"theme":selected["theme"]}))}">Reset filters</a></form></section>'
            f'<section class="panel" id="coverage"><h2>Control coverage</h2>{"".join(controls) or "<p>No matching jobs.</p>"}</section>'
            f'<section class="panel" id="findings"><h2>Findings explorer</h2><p>{len(visible)} of {s["findings"]} findings · synthetic assertions, not verified vulnerabilities</p><div class="scroll" tabindex="0" aria-label="Findings table"><table><thead><tr><th>Engine</th><th>Reason</th><th>OWASP context</th><th>Severity</th><th>Finding ID</th></tr></thead><tbody>{rows}</tbody></table></div>{"<p>No matching findings.</p>" if not rows else ""}</section>'
            f'<section class="panel" id="baseline"><h2>Baseline comparison</h2>{comparison}<h3>Blocking gates</h3><ul>{gates}</ul></section>'
            f'<section class="panel" id="evidence"><h2>Evidence inspector</h2><dl><dt>Run ID</dt><dd><code>{esc(model["run_id"])}</code></dd><dt>Source SHA-256</dt><dd><code>{esc(model["source_evidence_sha256"])}</code></dd></dl><p>Structural integrity checked; authenticity and execution are not proven.</p></section>'
            f'<section class="panel" id="exports"><h2>Report exports</h2><p>Full snapshot, independent of view filters. Raw evidence not served.</p>{exports}</section></main></body></html>')


class LocalServer(HTTPServer):
    def server_bind(self):
        # HTTPServer normally performs a reverse DNS lookup via getfqdn.
        # The dashboard is bound to a literal loopback address and needs no DNS.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(3)
        return conn, addr

    def handle_error(self, request, client_address):
        pass


def create_server(evidence, baseline=None, port=0):
    if type(port) is not int or not 0 <= port <= 65535:
        raise InputError('invalid_dashboard_port')
    model = build_report(evidence, baseline)
    exports = {fmt: render(evidence, fmt, baseline)[0].encode('utf-8') for fmt in EXPORTS}
    root = '/' + secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        server_version = 'AuthZProof'
        sys_version = ''
        protocol_version = 'HTTP/1.0'

        def log_message(self, *args):
            pass

        def respond(self, code, body=b'', content_type='text/plain; charset=utf-8', filename=None):
            self.close_connection = True
            self.send_response(code)
            for name, value in [('Content-Type', content_type), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                                ('Content-Security-Policy', CSP), ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'),
                                ('Referrer-Policy', 'no-referrer'), ('Cross-Origin-Resource-Policy', 'same-origin'), ('Connection', 'close')]:
                self.send_header(name, value)
            if filename:
                self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        def send_error(self, code, message=None, explain=None):
            self.respond(code, b'Request rejected')

        def do_GET(self):
            host = f'127.0.0.1:{self.server.server_port}'
            origin = self.headers.get_all('Origin', [])
            fetch = self.headers.get_all('Sec-Fetch-Site', [])
            if (self.headers.get_all('Host', []) != [host] or origin not in ([], ['http://' + host]) or
                    fetch not in ([], ['none'], ['same-origin']) or self.headers.get_all('Transfer-Encoding') or
                    self.headers.get_all('Content-Length', []) not in ([], ['0'])):
                return self.respond(403, b'Request rejected')
            if len(self.path) > 2048 or not self.path.startswith('/') or self.path.startswith('//') or '#' in self.path:
                return self.respond(400, b'Request rejected')
            try:
                target = urlsplit(self.path)
                if target.path == root + '/':
                    data = page(model, root, filters(target.query)).encode('utf-8')
                    return self.respond(200, data, 'text/html; charset=utf-8')
                for fmt, (mime, filename) in EXPORTS.items():
                    if target.path == root + '/export/' + fmt and not target.query:
                        return self.respond(200, exports[fmt], mime + '; charset=utf-8', filename)
            except (InputError, ValueError):
                return self.respond(400, b'Request rejected')
            return self.respond(404, b'Not found')

    server = LocalServer(('127.0.0.1', port), Handler)
    return server, f'http://127.0.0.1:{server.server_port}{root}/'


def configure_parser(parser):
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--lab', choices=('fixed', 'vulnerable'))
    source.add_argument('--evidence', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--port', type=int, default=0)


def execute(args):
    evidence = run(lab_manifest(args.lab)) if args.lab else read_json(args.evidence)
    baseline = read_json(args.baseline) if args.baseline else None
    try:
        server, url = create_server(evidence, baseline, args.port)
    except OSError as exc:
        raise InputError('dashboard_bind_failed') from exc
    with server:
        print(f'Local read-only dashboard: {url}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only local synthetic evidence dashboard')
    configure_parser(parser)
    try:
        return execute(parser.parse_args(argv))
    except InputError:
        print('AuthZProof dashboard input error', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
