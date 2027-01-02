"""Agent guide (Védís interface slice, 2026-12-28).

The one door an agent or a script reads first. Samverk's
contract (S-237) is complete and honest, but it is a
contract -- written for the builders of surfaces, not
for the agent who arrives at midnight with a token and
a job. This module distils the standing facts that
agent needs into one structured guide, and renders the
same guide as Markdown a principal can hand over whole.

- **Built from the house's own constants, never copied.**
  The API base is `api_contract.API_BASE`, the token
  prefix is `access_tokens.TOKEN_PREFIX`, the permission
  ladder is `permission_engine.ROLES`, and every API
  path the guide names is checked against
  `api_contract.API_RESOURCES` by the battery -- if the
  contract moves, the guide's tests fail before an
  agent is misled.
- **Addresses are shapes, never literals.** Clone
  addresses are built from the caller's own instance
  base (and SSH host, when SSH is in play). No address
  of any real instance is written here (the house law:
  addresses live in configuration, not in code).
- **Parity is the first fact.** S-364: an agent account
  is an ordinary account -- same stores, same scopes,
  same revocation, judged by the same permission
  engine. The guide says so at the top, because an
  agent that expects a side door will waste its job
  looking for one.
- **Errors and limits are part of the guide.** The one
  problem format, the uniform not-found, the error id,
  and the cursor law are stated where an agent plans,
  not discovered where an agent fails.

Pure code: no store, no audit event, no migration.
"""

from __future__ import annotations

from .access_tokens import TOKEN_PREFIX
from .api_contract import API_BASE
from .permission_engine import ROLES

SERVICE = "samverk"

ROLE_WORDS = {
    "read": "see the repository and read its code, "
            "issues, and pull requests",
    "triage": "read, and help order the work: label, "
              "assign, and close issues and pull requests",
    "write": "triage, and push branches and open and "
             "update pull requests",
    "maintain": "write, and tend the repository's "
                "settings, branches, and membership short "
                "of the destructive acts",
    "admin": "everything, including the destructive "
             "acts the hall sudo-gates",
}

# The first-change journey, as (words, method, API path).
# Paths are contract paths (API_RESOURCES), checked by
# the battery; git steps carry method "git" and the
# address shape they use.
_FIRST_CHANGE = (
    ("Discover the contract from its own front door.",
     "GET", API_BASE),
    ("Read your own seat: the account your token "
     "speaks for.", "GET", "/api/v1/users/{username}"),
    ("Create the repository under your own name, if "
     "the job needs a new one.",
     "POST", "/api/v1/repos"),
    ("Clone it, on the branch-per-job pattern your "
     "house keeps.", "git", "https"),
    ("Push your branch. Never push to the branch "
     "everyone shares.", "git", "https"),
    ("Open the pull request from your branch.",
     "POST", "/api/v1/repos/{owner}/{repo}/pulls"),
    ("Read the review state until it answers.",
     "GET", "/api/v1/repos/{owner}/{repo}/pulls"),
)


def _clean_base(base_url: object) -> str:
    base = str(base_url or "").strip().rstrip("/")
    if not base:
        raise ValueError(
            "The guide needs the instance's own base "
            "address; addresses live in configuration, "
            "never in this module.")
    return base


def https_clone_url(base_url: object, owner: str, repo: str) -> str:
    """The HTTPS clone address for one repository."""
    return f"{_clean_base(base_url)}/{owner}/{repo}.git"


def ssh_clone_url(ssh_host: object, owner: str, repo: str) -> str:
    """The SSH clone address for one repository. The
    host is the caller's configured SSH door, named by
    the caller -- never by this module."""
    host = str(ssh_host or "").strip()
    if not host:
        raise ValueError(
            "The SSH clone address needs the instance's "
            "configured SSH host.")
    return f"git@{host}:{owner}/{repo}.git"


def agent_guide(base_url: object, ssh_host: object = None) -> dict:
    """The structured guide: everything an agent needs
    to start, in the order it needs it."""
    base = _clean_base(base_url)
    guide = {
        "service": SERVICE,
        "instance": base,
        "api_base": API_BASE,
        "discovery": {
            "method": "GET",
            "url": f"{base}{API_BASE}",
            "answers": "the base, the version, and the "
                       "resource families the contract "
                       "holds -- discover before you guess",
        },
        "parity": (
            "An agent account is an ordinary account "
            "(S-364): the same token and key stores, the "
            "same scopes, the same revocation, judged by "
            "the same permission engine on every surface. "
            "There is no side door; provenance is shown, "
            "never a rank."),
        "authentication": [
            {
                "kind": "bearer_token",
                "use": "API calls",
                "header": "Authorization: Bearer <token>",
                "token_prefix": TOKEN_PREFIX,
                "minted_at": "/settings/tokens",
                "notes": "Minted by the account holder on "
                         "the Access tokens page; shown "
                         "exactly once. A fine-grained "
                         "token is bound to one repository "
                         "and named permissions -- prefer "
                         "it for a scoped job.",
            },
            {
                "kind": "basic_token",
                "use": "git over HTTPS",
                "header": "Authorization: Basic "
                          "<base64(username:token)>",
                "notes": "The password is a token, never "
                         "the account password.",
            },
            {
                "kind": "ssh_key",
                "use": "git over SSH",
                "notes": "A key registered on the "
                         "account; per-repository deploy "
                         "keys exist for read-or-write "
                         "doors that belong to one "
                         "repository alone.",
            },
        ],
        "clone": {
            "https": f"{base}/{{owner}}/{{repo}}.git",
            "ssh": (f"git@{str(ssh_host).strip()}:"
                    "{owner}/{repo}.git"
                    if ssh_host else None),
        },
        "permissions": {
            "ladder": list(ROLES),
            "words": {role: ROLE_WORDS[role] for role in ROLES},
            "law": "Every surface -- web, API, git -- is "
                   "judged by the one permission engine. "
                   "A repository you may not see answers "
                   "exactly as one that does not exist.",
        },
        "first_change_journey": [
            {"step": words, "method": method, "path": path}
            for words, method, path in _FIRST_CHANGE
        ],
        "errors": {
            "shape": "One problem format for every API "
                     "failure: the same canonical words "
                     "a human reads on the error page.",
            "not_found": "Uniform: private and missing "
                         "are answered in the same words, "
                         "so the answer leaks nothing.",
            "error_id": "Server failures carry an opaque "
                        "error id; quote it when you ask "
                        "for help -- it is the whole "
                        "bridge to the server log.",
        },
        "pagination": {
            "style": "keyset cursor over a stable ordering",
            "law": "A cursor is a position, never a "
                   "credential; replaying one gains "
                   "nothing but the page it names.",
        },
        "health": {
            "url": f"{base}/healthz",
            "law": "Answers honestly, including 'down' "
                   "when the database is broken; it never "
                   "says ok to be polite.",
        },
    }
    return guide


def render_agent_guide_markdown(
        base_url: object, ssh_host: object = None) -> str:
    """The guide as one Markdown document, in reading
    order, fit to hand to an agent whole."""
    g = agent_guide(base_url, ssh_host)
    lines = [
        "# Samverk — the agent guide",
        "",
        f"Instance: {g['instance']}",
        "",
        g["parity"],
        "",
        "## Discover first",
        "",
        f"`GET {g['discovery']['url']}` — "
        f"{g['discovery']['answers']}.",
        "",
        "## Authenticate",
        "",
    ]
    for auth in g["authentication"]:
        line = (f"- **{auth['kind']}** "
                f"({auth['use']}): {auth['notes']}")
        if auth.get("token_prefix"):
            line += (f" Tokens begin with "
                     f"`{auth['token_prefix']}`, so they are "
                     f"recognised at a glance.")
        lines.append(line)
    lines += [
        "",
        "## Clone",
        "",
        f"- HTTPS: `{g['clone']['https']}`",
    ]
    if g["clone"]["ssh"]:
        lines.append(f"- SSH: `{g['clone']['ssh']}`")
    lines += [
        "",
        "## Permissions",
        "",
        "The ladder, lowest to highest: "
        + ", ".join(g["permissions"]["ladder"]) + ".",
        "",
    ]
    for role in g["permissions"]["ladder"]:
        lines.append(
            f"- **{role}** — {g['permissions']['words'][role]}.")
    lines += [
        "",
        g["permissions"]["law"],
        "",
        "## Your first change",
        "",
    ]
    for i, step in enumerate(g["first_change_journey"], 1):
        lines.append(
            f"{i}. {step['step']} "
            f"({step['method']} {step['path']})")
    lines += [
        "",
        "## Errors and paging",
        "",
        f"- {g['errors']['shape']}",
        f"- {g['errors']['not_found']}",
        f"- {g['errors']['error_id']}",
        f"- Pagination: {g['pagination']['style']} — "
        f"{g['pagination']['law']}",
        "",
        f"Health: `GET {g['health']['url']}` — "
        f"{g['health']['law']}",
        "",
    ]
    return "\n".join(lines)
