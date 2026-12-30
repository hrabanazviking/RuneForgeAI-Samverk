"""The Samverk HTTP server skeleton (S-002).

Stdlib `http.server`, in the Samtal pattern: one threaded server, a
small explicit route table, JSON answers, and no stack traces or
internals ever sent to a client (error law, S-019 — adopted from the
first slice, not retrofitted).

Routes grow slice by slice; S-002 ships exactly one: the health route.
S-359 makes that route a real probe (health_status.probe_database:
a standing-but-broken database answers down, never a false ok) and
adds the admin status page at /admin/status on the standing seams
(S-006 session cookie -> S-359 admin door); see health_status.py.

S-009 adds the HTTP security baseline at the door: every
state-changing method (POST/PUT/PATCH/DELETE) must present a valid
CSRF token bound to its session cookie *before* routing — a request
that fails the check is refused 403 and reaches no handler, so a
route added by a later slice inherits the protection by construction
and cannot forget it. Safe methods never require a token.

C-001a gives the GET side its route register (routes.py): the
three GET routes are entries in one explicit register, the
handler dispatches only through it, and the path is decoded
strictly — a path that is not strictly decodable is refused
400 before it becomes a routing question.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from . import __version__
from .config import Config
from .csp import csp_header
from .errors import PublicError, log_internal_error, new_error_id, public_error_body
from .http_security import (
    CSRF_FORM_FIELD,
    CSRF_HEADER,
    build_clear_session_cookie,
    build_session_cookie,
    session_token_from_cookie_header,
    validate_csrf_token,
)
from .platform_seam import ensure_dir
from .routes import PathDecodeError, Route, RouteRegister

# A CSRF check needs the form field at most; bodies beyond this are
# not read for the gate (payload size law is S-255's, the gate only
# refuses early). Reading is bounded so a hostile Content-Length
# cannot make the handler allocate without limit.
_CSRF_BODY_LIMIT = 64 * 1024


def _health_payload(cfg: Config) -> tuple[int, dict]:
    """S-359: the health route probes the real database
    (read-only) and answers its verdict -- 200 ok or
    503 down -- never a constant ok."""
    from .health_status import healthz_payload, probe_database
    report = probe_database(cfg.db_path)
    return report.http_status, healthz_payload(report)


class _Handler(BaseHTTPRequestHandler):
    server_version = "Samverk"
    # Silence the default stderr access log; logging is S-018's domain.
    def log_message(self, format: str, *args) -> None:  # noqa: A003
        pass

    @property
    def _cfg(self) -> Config:
        return self.server.samverk_config  # type: ignore[attr-defined]

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        # S-016: every response carries the CSP — this is the one
        # send path, so no route can forget it.
        csp_name, csp_value = csp_header(self._cfg.csp_mode)
        self.send_header(csp_name, csp_value)
        pending = getattr(self, "_pending_cookie", None)
        if pending is not None:
            self.send_header("Set-Cookie", pending)
            self._pending_cookie = None
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, code: int, text: str) -> None:
        """S-359: the one HTML send path (the admin status
        page), carrying the same CSP law as _send_json."""
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        csp_name, csp_value = csp_header(self._cfg.csp_mode)
        self.send_header(csp_name, csp_value)
        pending = getattr(self, "_pending_cookie", None)
        if pending is not None:
            self.send_header("Set-Cookie", pending)
            self._pending_cookie = None
        self.end_headers()
        self.wfile.write(body)

    # -- S-019 error law --

    def _send_error(self, status: int, code: str,
                    error_id: str | None = None) -> None:
        """The only way an error leaves this server: a registered
        code shaped as S-240's one problem format under an
        opaque id (errors.py + error_shape.py), nothing else."""
        self._send_json(
            status, public_error_body(code, error_id, status=status))

    def _guarded(self, handler) -> None:
        """Run *handler* under the error law. A PublicError is
        answered with its own code/status; anything unexpected
        becomes a 500 whose body carries only `internal` + the
        error id, while the full detail goes to the server log
        under that same id."""
        try:
            handler()
        except PublicError as exc:
            self._send_error(exc.status, exc.code)
        except Exception as exc:  # noqa: BLE001 — the law is the catch
            error_id = new_error_id()
            log_internal_error(error_id, exc)
            try:
                self._send_error(500, "internal", error_id)
            except Exception:
                pass  # the client is gone; the log already has it

    def send_error(self, code, message=None, explain=None) -> None:
        """Base-class error pages (malformed requests, unknown
        methods) are HTML carrying internals — replaced wholesale
        with the S-019 JSON shape."""
        error_code = {
            400: "bad_request", 404: "not_found",
            405: "method_not_allowed", 501: "method_not_allowed",
        }.get(code, "internal" if code >= 500 else "bad_request")
        try:
            self._send_error(code, error_code)
        except Exception:
            pass

    # -- S-009 cookie helpers (used by the auth slices of Part II) --

    def set_session_cookie(self, token: str) -> None:
        """Queue the baseline session cookie on the next response."""
        self._pending_cookie = build_session_cookie(
            token, secure=self._cfg.secure_cookies
        )

    def clear_session_cookie(self) -> None:
        self._pending_cookie = build_clear_session_cookie(
            secure=self._cfg.secure_cookies
        )

    # -- S-009 CSRF gate --

    def _submitted_csrf_token(self) -> str | None:
        header_token = self.headers.get(CSRF_HEADER)
        if header_token:
            return header_token
        content_type = (self.headers.get("Content-Type") or "")
        if not content_type.startswith("application/x-www-form-urlencoded"):
            return None
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None
        if length <= 0 or length > _CSRF_BODY_LIMIT:
            return None
        raw = self.rfile.read(length)
        try:
            form = parse_qs(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return None
        values = form.get(CSRF_FORM_FIELD)
        return values[0] if values else None

    def _csrf_ok(self) -> bool:
        session_token = session_token_from_cookie_header(
            self.headers.get("Cookie")
        )
        if session_token is None:
            return False
        return validate_csrf_token(session_token, self._submitted_csrf_token())

    def _route_state_changing(self) -> None:
        """The gate, then routing. Fails closed: no valid token bound
        to the caller's own session cookie means no handler runs."""
        if not self._csrf_ok():
            self._send_error(403, "csrf_failed")
            return
        # No state-changing routes exist yet (Part II adds the first);
        # a request that passed the gate honestly reaches routing.
        self._send_error(404, "not_found")

    def _handle_state_changing(self) -> None:
        self._guarded(self._route_state_changing)

    do_POST = _handle_state_changing
    do_PUT = _handle_state_changing
    do_PATCH = _handle_state_changing
    do_DELETE = _handle_state_changing

    def _admin_status(self) -> None:
        """S-359: GET /admin/status -- the caller's session
        cookie (S-006) resolved against the real database;
        anonymous or unknown answers 401, a signed-in
        non-admin 403, a site admin the gathered page.
        The service door (health_status.HealthStatus) is
        the law; this is only its HTTP face."""
        from . import db as _db
        from .accounts import AccountStore
        from .health_status import (
            HealthStatus, HealthStatusError, render_status_page)
        from .index_architecture import SearchIndexStore
        from .repositories import RepositoryStore
        from .sessions import SessionStore
        cfg = self._cfg
        if not cfg.db_path.is_file():
            self._send_error(401, "unauthorized")
            return
        conn = _db.connect(cfg.db_path)
        try:
            token = session_token_from_cookie_header(
                self.headers.get("Cookie"))
            viewer_id = (
                SessionStore(conn).authenticate(token) if token else None)
            if viewer_id is None:
                self._send_error(401, "unauthorized")
                return
            accounts = AccountStore(conn)
            service = HealthStatus(
                conn, accounts,
                SearchIndexStore(conn, RepositoryStore(
                    conn, cfg.data_root, accounts)),
                cfg.data_root)
            try:
                status = service.status(viewer_id)
            except HealthStatusError as exc:
                if exc.reason == "not_site_admin":
                    self._send_error(403, "unauthorized")
                else:
                    self._send_error(401, "unauthorized")
                return
            self._send_html(200, render_status_page(status))
        finally:
            conn.close()

    def _root(self) -> None:
        self._send_json(200, {"service": "samverk", "version": __version__})

    def _healthz(self) -> None:
        code, payload = _health_payload(self._cfg)
        self._send_json(code, payload)

    def _route_get(self) -> None:
        # C-001a: dispatch only through the register (routes.py);
        # a path that is not strictly decodable is a bad request
        # before it is a routing question.
        try:
            route = ROUTES.match("GET", self.path)
        except PathDecodeError:
            self._send_error(400, "bad_request")
            return
        if route is None:
            self._send_error(404, "not_found")
            return
        route.handler(self)

    def do_GET(self) -> None:
        self._guarded(self._route_get)


# C-001a: the route register — the single source of routing truth.
# Every GET route the composed server answers is an entry here
# and nowhere else; later composition slices add their entries
# here, in roadmap order.
ROUTES = RouteRegister([
    Route("GET", "/", "root", _Handler._root),
    Route("GET", "/healthz", "healthz", _Handler._healthz),
    Route("GET", "/admin/status", "admin_status", _Handler._admin_status),
])


def make_server(cfg: Config) -> ThreadingHTTPServer:
    """Build (but do not start) the HTTP server for *cfg*."""
    ensure_dir(cfg.data_root)
    httpd = ThreadingHTTPServer((cfg.host, cfg.port), _Handler)
    httpd.samverk_config = cfg  # type: ignore[attr-defined]
    return httpd


def serve(cfg: Config) -> None:
    """Run the server in the foreground until interrupted.

    S-015's bind law is enforced before anything listens:
    non-loopback plaintext without TLS is refused unless the
    operator override is armed, and arming it is audit-logged
    (see tls_policy). When TLS is configured the listening
    socket is wrapped and the scheme is https.
    """
    from .log_redaction import install_redaction
    from .tls_policy import enforce_with_audit, tls_configured

    posture = enforce_with_audit(cfg)
    # S-018: no log write from this process happens unfiltered.
    install_redaction()
    httpd = make_server(cfg)
    scheme = "http"
    if tls_configured(cfg):
        import ssl

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(str(cfg.tls_cert_file), str(cfg.tls_key_file))
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        scheme = "https"
    host, port = httpd.server_address[:2]
    print(f"samverk {__version__} listening on {scheme}://{host}:{port} "
          f"(data root: {cfg.data_root}, bind posture: {posture})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
