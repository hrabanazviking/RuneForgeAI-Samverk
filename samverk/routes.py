"""The route register (composition slice C-001a).

One explicit register is the single source of routing truth for the
composed server: every (method, path) the server answers is an entry
here, added deliberately, and the handler dispatches only through
the register \u2014 no ad-hoc path comparisons at call sites, no route
that exists only because a handler happens to check for it.

Path law \u2014 strict decoding. The request target's path is decoded
exactly once, strictly, before matching:

- the query string is discarded at the first '?';
- every '%' must be followed by two hex digits, the decoded bytes
  must be valid UTF-8, and the decoded path must not contain a NUL;
  any violation is a bad request (400), never a silently literal
  path and never a routing question;
- matching is exact on the decoded path \u2014 no prefix matching, no
  trailing-slash forgiveness, no segment normalization \u2014 so an
  encoded or doubled slash can never smuggle a request into a
  route it did not name exactly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Iterable
from urllib.parse import unquote_to_bytes


class PathDecodeError(ValueError):
    """The request path is not strictly decodable (answer 400)."""


_BAD_ESCAPE = re.compile(r"%(?![0-9A-Fa-f]{2})")


def decode_path(raw_target: str) -> str:
    """Return the strictly decoded path of a request target.

    Raises PathDecodeError on a malformed percent escape, on
    decoded bytes that are not valid UTF-8, or on a NUL in the
    decoded path.
    """
    raw_path = raw_target.split("?", 1)[0]
    if _BAD_ESCAPE.search(raw_path):
        raise PathDecodeError("malformed percent escape in path")
    try:
        path = unquote_to_bytes(raw_path).decode("utf-8", "strict")
    except UnicodeDecodeError as exc:
        raise PathDecodeError("path is not valid UTF-8") from exc
    if "\x00" in path:
        raise PathDecodeError("NUL in path")
    return path


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    name: str
    handler: Callable[[Any], None]  # called with the handler instance


class RouteRegister:
    """A validated table of routes; matching is exact."""

    def __init__(self, routes: Iterable[Route]):
        table: dict[tuple[str, str], Route] = {}
        for route in routes:
            if not route.path.startswith("/") or "?" in route.path:
                raise ValueError(f"bad route path: {route.path!r}")
            key = (route.method, route.path)
            if key in table:
                raise ValueError(
                    f"duplicate route: {route.method} {route.path}")
            table[key] = route
        self._table = table

    def __len__(self) -> int:
        return len(self._table)

    def routes(self) -> tuple[Route, ...]:
        return tuple(self._table.values())

    def match(self, method: str, raw_target: str) -> Route | None:
        """The route for (method, target), or None when no entry
        names it. Raises PathDecodeError when the target's path is
        not strictly decodable \u2014 the caller answers 400."""
        return self._table.get((method, decode_path(raw_target)))
