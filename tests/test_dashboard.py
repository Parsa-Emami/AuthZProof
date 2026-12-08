import copy
import http.client
import json
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from authzproof.dashboard import create_server, filters, page
from authzproof.input import InputError
from authzproof.orchestration import lab_manifest, run
from authzproof.reporting import build_report


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed = run(lab_manifest())
        cls.faulty = run(lab_manifest('vulnerable'))
        cls.model = build_report(cls.faulty, cls.fixed)
        cls.server, url = create_server(cls.faulty, cls.fixed)
        cls.url = urlsplit(url)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    def request(self, path=None, method='GET', headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.url.port, timeout=5)
        try:
            conn.request(method, self.url.path if path is None else path, headers=headers or {})
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read().decode('utf-8')
        finally:
            conn.close()

    def test_loopback_and_capability(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
        self.assertEqual(self.request('/')[0], 404)
        self.assertEqual(self.request('/wrong/')[0], 404)
        self.assertEqual(self.request()[0], 200)

    def test_overview(self):
        status, headers, body = self.request()
        self.assertEqual(status, 200)
        for value in ('Authorization overview', 'BLOCKED', '20 of 20 findings', 'Baseline comparison', 'Evidence inspector', 'Report exports', 'Skip to content'):
            self.assertIn(value, body)
        self.assertNotIn('synthetic-member', body)
        self.assertNotIn('synthetic-mutation', body)

    def test_security_headers(self):
        _, headers, _ = self.request()
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['X-Frame-Options'], 'DENY')
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
        self.assertNotIn('Access-Control-Allow-Origin', headers)

    def test_host_and_origin(self):
        for headers in ({'Host': 'evil.invalid'}, {'Origin': 'http://evil.invalid'}, {'Sec-Fetch-Site': 'cross-site'}, {'Sec-Fetch-Site': 'same-site'}, {'Content-Length': '1'}, {'Transfer-Encoding': 'chunked'}):
            with self.subTest(headers=headers):
                self.assertEqual(self.request(headers=headers)[0], 403)
        self.assertEqual(self.request(headers={'Origin': 'http://' + self.url.netloc, 'Sec-Fetch-Site': 'same-origin'})[0], 200)

    def test_read_only(self):
        for method in ('POST', 'PUT', 'DELETE', 'OPTIONS', 'HEAD'):
            self.assertEqual(self.request(method=method)[0], 501)
        for path in ('export/evidence', 'export/../json', 'export/json?x=1'):
            self.assertEqual(self.request(self.url.path + path)[0], 404)

    def test_filter_and_theme(self):
        _, _, body = self.request(self.url.path + '?engine=authn&theme=dark&sort=reason&status=fail&q=missing')
        self.assertIn('class="dark"', body)
        self.assertIn('0 of 20 findings', body)
        self.assertIn('No matching findings', body)
        self.assertNotIn('mutation ·', body)
        self.assertIn('authn ·', body)

    def test_invalid_query(self):
        for query in ('theme=unknown', 'engine=all&engine=authn', 'unknown=1', 'q=' + 'a'*81):
            self.assertEqual(self.request(self.url.path + '?' + query)[0], 400)

    def test_escaping(self):
        _, _, body = self.request(self.url.path + '?q=%22%3E%3Cscript%3Ealert%281%29%3C%2Fscript%3E')
        self.assertNotIn('<script>', body)
        self.assertIn('&lt;script&gt;', body)

    def test_exports(self):
        for fmt in ('json', 'sarif', 'junit', 'html'):
            with self.subTest(fmt=fmt):
                code, headers, body = self.request(self.url.path + 'export/' + fmt)
                self.assertEqual(code, 200)
                self.assertIn('attachment;', headers['Content-Disposition'])
                self.assertNotIn('synthetic-mutation', body)
                if fmt == 'json':
                    self.assertEqual(json.loads(body)['summary']['findings'], 20)
                elif fmt == 'sarif':
                    self.assertEqual(len(json.loads(body)['runs'][0]['results']), 21)
                elif fmt == 'junit':
                    self.assertEqual(ET.fromstring(body).attrib['failures'], '9')
                else:
                    self.assertIn('Baseline comparison', body)

    def test_reject_invalid_evidence_before_binding(self):
        bad = copy.deepcopy(self.fixed)
        bad['summary']['passed'] = 0
        with self.assertRaises(InputError):
            create_server(bad)
        with self.assertRaises(InputError):
            create_server(self.fixed, port=True)

    def test_fixed_view(self):
        output = page(build_report(self.fixed), '/synthetic-root', filters(''))
        self.assertIn('No baseline supplied', output)
        self.assertIn('0 of 0 findings', output)
        self.assertIn('>PASS</p>', output)

    def test_bind_avoids_reverse_dns(self):
        with patch('socket.getfqdn', side_effect=AssertionError('unexpected DNS lookup')):
            server, url = create_server(self.fixed)
            try:
                self.assertEqual(server.server_name, '127.0.0.1')
                self.assertEqual(server.server_port, urlsplit(url).port)
            finally:
                server.server_close()

    def test_fresh_capability(self):
        server, url = create_server(self.fixed)
        try:
            self.assertNotEqual(urlsplit(url).path, self.url.path)
        finally:
            server.server_close()
