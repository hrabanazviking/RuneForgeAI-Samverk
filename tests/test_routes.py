"""C-001a acceptance battery: the route register and strict
path decoding.

Acceptance (composition slice C-001a): one explicit route
register is the single source of routing truth for the composed
server's three GET routes (/, /healthz, /admin/status); the
request path is decoded strictly \u2014 malformed escapes, non-UTF-8
bytes and NULs are refused 400 before routing; matching is
exact on the decoded path.

Counted with: python3 -m unittest discover -s tests -v
"""
from __future__ import annotations
import http.client, json, sys, tempfile, threading, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from samverk.config import Config
from samverk.routes import (PathDecodeError, Route, RouteRegister,
                            decode_path)
from samverk.server import ROUTES, make_server


def _noop(handler):
    pass


class DecodePathTests(unittest.TestCase):
    def test_plain_path_and_query(self):
        self.assertEqual(decode_path("/healthz"), "/healthz")
        self.assertEqual(decode_path("/healthz?x=1"), "/healthz")
        self.assertEqual(decode_path("/"), "/")

    def test_percent_decoding_is_applied_once(self):
        self.assertEqual(decode_path("/%68ealthz"), "/healthz")
        self.assertEqual(decode_path("/caf%C3%A9"), "/caf\u00e9")
        # %25 decodes to a literal '%', never re-decoded.
        self.assertEqual(decode_path("/%252f"), "/%2f")

    def test_malformed_escapes_refused(self):
        for bad in ("/%zz", "/%", "/%1", "/healthz%", "/%2"):
            with self.assertRaises(PathDecodeError, msg=bad):
                decode_path(bad)

    def test_non_utf8_and_nul_refused(self):
        for bad in ("/%ff%fe", "/%00", "/a%00b"):
            with self.assertRaises(PathDecodeError, msg=bad):
                decode_path(bad)


class RegisterLawTests(unittest.TestCase):
    def test_duplicate_and_bad_paths_refused(self):
        with self.assertRaises(ValueError):
            RouteRegister([Route("GET", "/x", "a", _noop),
                           Route("GET", "/x", "b", _noop)])
        with self.assertRaises(ValueError):
            RouteRegister([Route("GET", "x", "a", _noop)])
        with self.assertRaises(ValueError):
            RouteRegister([Route("GET", "/x?y", "a", _noop)])
        # The same path under another method is a different route.
        reg = RouteRegister([Route("GET", "/x", "a", _noop),
                             Route("POST", "/x", "b", _noop)])
        self.assertEqual(len(reg), 2)

    def test_server_register_is_exactly_the_three_get_routes(self):
        self.assertEqual(
            {(r.method, r.path, r.name) for r in ROUTES.routes()},
            {("GET", "/", "root"),
             ("GET", "/healthz", "healthz"),
             ("GET", "/admin/status", "admin_status")})

    def test_match_is_exact_on_the_decoded_path(self):
        self.assertEqual(ROUTES.match("GET", "/healthz").name, "healthz")
        self.assertEqual(ROUTES.match("GET", "/%68ealthz").name, "healthz")
        self.assertEqual(ROUTES.match("GET", "/healthz?x=1").name, "healthz")
        self.assertIsNone(ROUTES.match("GET", "/healthz/"))
        self.assertIsNone(ROUTES.match("GET", "//healthz"))
        self.assertIsNone(ROUTES.match("GET", "/%2Fhealthz"))
        self.assertIsNone(ROUTES.match("POST", "/healthz"))
        self.assertIsNone(ROUTES.match("GET", "/nope"))
        with self.assertRaises(PathDecodeError):
            ROUTES.match("GET", "/%zz")


class LiveServerTests(unittest.TestCase):
    """The composed server, over real HTTP, answered by the register."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        root = Path(self._td.name)
        httpd = make_server(Config(host="127.0.0.1", port=0, data_root=root))
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)
        self.port = httpd.server_address[1]

    def _get(self, target):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", target)
        resp = conn.getresponse()
        body = resp.read()
        conn.close()
        return resp.status, body

    def test_three_routes_answer(self):
        status, body = self._get("/")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["service"], "samverk")
        self.assertIn("version", payload)
        status, body = self._get("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        # The admin door is live: a bare data root has no database
        # file, so the route answers its honest 401, never a 404.
        status, _ = self._get("/admin/status")
        self.assertEqual(status, 401)

    def test_unknown_and_inexact_paths_are_404(self):
        # Note: a literal "//healthz" never reaches the register —
        # BaseHTTPRequestHandler collapses a leading "//" in the
        # request target before dispatch. The register itself
        # refuses it (RegisterLawTests); the encoded form below
        # is decoded by the register and refused here.
        for target in ("/nope", "/healthz/", "/%2Fhealthz"):
            status, body = self._get(target)
            problem = json.loads(body)
            self.assertEqual(status, 404, target)
            self.assertEqual(problem["status"], 404, target)
            self.assertTrue(problem["type"].endswith("/not_found"), target)

    def test_undecodable_path_is_400_not_404(self):
        status, body = self._get("/%zz")
        problem = json.loads(body)
        self.assertEqual(status, 400)
        self.assertEqual(problem["status"], 400)
        self.assertTrue(problem["type"].endswith("/bad_request"))


if __name__ == "__main__":
    unittest.main()
