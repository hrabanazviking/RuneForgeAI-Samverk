"""Help hall (Védís interface slice, 2026-12-28).

Samverk had a user guide as a document (docs/USER_GUIDE.md)
and plain-language laws inside every module, but no help
*inside the hall*: a newcomer standing on a page had
nowhere in the app itself to learn the next thing. This
module is that room -- a registry of help topics written
in plain words, each one a short path of steps, each step
naming the surface it happens on.

- **One registry, frozen.** `TOPICS` names every help
  topic once: slug, group, title, a plain summary, the
  steps in order, the topics to read next, and the
  document that governs the facts. A step may name a
  layout-shell surface; naming one the shell does not
  know is a construction error, refused by the dataclass
  itself, so help can never point at a door that does
  not exist in the skeleton (S-382).
- **Honest doors.** Where a door is contracted but not
  yet a page (repository creation is the standing
  example: the API door is landed, the web page is the
  composition wave's), the words say exactly that --
  help never dresses a contract up as a standing page.
- **Rendering is the house idiom.** Pages are full HTML
  documents in S-113's shape: the S-382 primary
  navigation with Help as the current surface, every
  value escaped through S-010, no script ever emitted.
- **Agents are readers too.** The `for-agents` topic is
  the human-readable face of the same facts
  `agent_guide.py` serves to scripts; the two are kept
  in step by their batteries.

Pure code: no store, no audit event, no migration.
"""

from __future__ import annotations

from dataclasses import dataclass

from .escaping import escape_html_attr, escape_html_text
from .layout_shell import SURFACES, render_nav


class HelpPageError(ValueError):
    def __init__(self, reason: str, message: str = ""):
        super().__init__(message or reason)
        self.reason = reason


@dataclass(frozen=True)
class HelpStep:
    words: str
    surface: str | None = None  # a layout-shell surface key

    def __post_init__(self):
        if not self.words:
            raise HelpPageError(
                "step_incomplete", "A help step needs its words.")
        if self.surface is not None and self.surface not in SURFACES:
            raise HelpPageError(
                "step_surface_unknown",
                f"No surface named {self.surface!r} stands in the "
                "S-382 shell; help may not point at a missing door.")


@dataclass(frozen=True)
class HelpTopic:
    slug: str
    group: str
    title: str
    summary: str
    steps: tuple[HelpStep, ...]
    see_also: tuple[str, ...] = ()
    governed_by: str = ""

    def __post_init__(self):
        if not self.slug or not self.group or not self.title \
                or not self.summary or not self.steps:
            raise HelpPageError(
                "topic_incomplete",
                "A help topic needs a slug, a group, a title, a "
                "plain summary, and at least one step.")


def _t(slug, group, title, summary, steps, see_also=(), governed_by=""):
    return HelpTopic(
        slug=slug, group=group, title=title, summary=summary,
        steps=tuple(
            HelpStep(words, surface) for words, surface in steps),
        see_also=tuple(see_also), governed_by=governed_by)


_TOPICS = (
    _t(
        "start-here", "First day", "Start here: what Samverk is",
        "Samverk is this house's own forge: the place our "
        "repositories, issues, and pull requests live, under "
        "our own roof instead of a landlord's. Everything "
        "here is found from the home page, and every page "
        "wears the same navigation in the same order.",
        [
            ("Look at the navigation at the top of any page. "
             "It never changes its order or its names, so "
             "anything you learn to find once, you can find "
             "forever.", "home"),
            ("Browse the repositories the house already "
             "holds; reading is the fastest way to learn "
             "the shape of the place.", "repositories"),
            ("When you are ready to keep work of your own "
             "here, mint an access token and create your "
             "first repository -- the two topics after this "
             "one walk both, step by step.", "tokens"),
        ],
        see_also=("access-tokens", "create-a-repository"),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "your-account", "First day", "Your account",
        "Your account is your seat in the hall. Humans and "
        "agents hold exactly the same kind of seat, with "
        "the same keys, tokens, and rights; nothing about "
        "an account marks its holder down.",
        [
            ("Register with a username and a password the "
             "instance's registration law accepts. An "
             "administrator may set the hall to invite-only; "
             "then an invitation is the door, and there is "
             "no shame in asking for one.", None),
            ("Sign in. Your session lives in your browser; "
             "signing out ends it, and the session page "
             "under Settings lists the sessions you hold.",
             "settings"),
            ("If you forget your password, the password "
             "reset door mails you a short-lived link; "
             "nobody in the hall can read or recover the "
             "old password, by design.", None),
        ],
        see_also=("stay-safe",),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "access-tokens", "First day", "Access tokens",
        "A token is a key you mint for a script, a tool, or "
        "an agent, so nothing ever needs your account "
        "password. Tokens begin with svk_ so they are "
        "recognised at a glance -- in a log, in a leak, "
        "anywhere.",
        [
            ("Open the Access tokens page from Settings.",
             "tokens"),
            ("Choose the kind. A classic token carries the "
             "scopes you name. A fine-grained token is "
             "bound to exactly one repository and only the "
             "permissions you name on it -- prefer it "
             "whenever one repository is all the work "
             "touches.", "tokens"),
            ("Copy the token at once: it is shown exactly "
             "once, and the hall keeps only its fingerprint "
             "afterwards. If you lose it, revoke it and "
             "mint another -- that is cheap and safe.",
             "tokens"),
            ("Revoke a token the moment it is no longer "
             "needed or might have leaked. Revoking is "
             "immediate and is never a rude act.", "tokens"),
        ],
        see_also=("stay-safe", "for-agents"),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "create-a-repository", "First day", "Create a repository",
        "A repository is a home for one piece of work: its "
        "code, its history, its issues, and its pull "
        "requests, all under one roof.",
        [
            ("Choose New repository. The name must be one "
             "the naming law accepts, and it lives under "
             "your own name.", "new_repository"),
            ("Write a description in plain words -- it is "
             "the first thing a wanderer reads.", None),
            ("Choose the visibility. Private means only "
             "people you grant may even see that the "
             "repository exists; the hall's default is "
             "private, and a repository you cannot see is "
             "indistinguishable from one that is not "
             "there.", None),
            ("Honest note: the landed creation door today "
             "is the API -- POST /api/v1/repos with your "
             "token -- and the web page is being composed "
             "onto the same law. The guide for scripts "
             "(the for-agents topic) shows the exact call.",
             None),
        ],
        see_also=("clone-and-first-push", "for-agents"),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "clone-and-first-push", "Every day", "Clone and first push",
        "Samverk speaks ordinary git. If you know git "
        "anywhere, you know it here; nothing about the "
        "commands is special to this hall.",
        [
            ("Open the repository's home. An empty "
             "repository shows the exact clone and "
             "first-push commands for its own address -- "
             "copy them from there rather than typing "
             "from memory.", "repositories"),
            ("Clone over HTTPS with your username and a "
             "token as the password, or over SSH with a "
             "key you registered on your account. Your "
             "account password is never a git password.",
             None),
            ("Push a first commit. The repository home "
             "fills in: files, history, and the doors to "
             "issues and pull requests.", "repositories"),
        ],
        see_also=("pull-requests",),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "issues", "Every day", "Issues",
        "An issue is a named piece of work or a named "
        "problem, kept where everyone who shares the "
        "repository can see it, discuss it, and close it "
        "when it is done.",
        [
            ("Open the repository's Issues and choose New "
             "issue. Say what is wrong or wanted in plain "
             "words; a template may offer you a shape.",
             "issues"),
            ("Labels say what kind of thing it is; "
             "assignees say whose hands it is in; a "
             "milestone says which season it belongs to.",
             "issues"),
            ("Close the issue when the work lands, and "
             "say where it landed. A closed issue is a "
             "kept promise, not a deleted one.", "issues"),
        ],
        see_also=("pull-requests",),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "pull-requests", "Every day", "Pull requests",
        "A pull request proposes a change: a branch, "
        "offered to a repository, reviewed in the open, "
        "and merged only when the review is satisfied. "
        "It is how this house keeps its work honest.",
        [
            ("Push your work on a branch of your own -- "
             "never work directly on the branch everyone "
             "shares.", None),
            ("Open a pull request from the branch. Its "
             "page shows the commits, the changed files, "
             "and the conversation in one place.",
             "pull_requests"),
            ("Answer review comments on the lines they "
             "name; push further commits to the same "
             "branch and the request updates itself.",
             "pull_requests"),
            ("When the required reviews are satisfied, "
             "merge -- or let the author merge. The "
             "request keeps the whole story afterwards.",
             "pull_requests"),
        ],
        see_also=("review-a-change", "issues"),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "review-a-change", "Every day", "Review a change",
        "Reviewing is reading with the right to answer. "
        "A good review is prompt, plain, and kind; it "
        "judges the work, never the worker.",
        [
            ("Open the pull request and read the changed "
             "files first, then the conversation -- in "
             "that order, so the code speaks before the "
             "argument does.", "pull_requests"),
            ("Comment on the exact lines you mean. A "
             "comment that names its line is worth ten "
             "that gesture at the whole.", "pull_requests"),
            ("End with a verdict in words: approve, or "
             "request changes and say which changes. A "
             "silent review is a door left shut.",
             "pull_requests"),
        ],
        see_also=("pull-requests",),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "mirrors", "Every day", "Mirrors",
        "A mirror is a repository that keeps itself equal "
        "to another. Pull mirrors bring work in from "
        "elsewhere; push mirrors carry this hall's work "
        "onward.",
        [
            ("Open Mirrors under Settings and choose New "
             "mirror; name the source address and how "
             "often it should be fetched.", "new_mirror"),
            ("A pull mirror is read-only here, by law: "
             "the mirror's whole duty is to stay equal to "
             "its source, so pushes to it are refused "
             "with the reason stated. To change mirrored "
             "work, change it at the source -- or ask an "
             "administrator to make the repository native.",
             "mirrors"),
            ("A mirror is not advertised as ready until "
             "its first fetch completes; the hall would "
             "rather show you 'not yet' than a stale "
             "copy wearing a fresh face.", "mirrors"),
        ],
        see_also=("create-a-repository",),
        governed_by="docs/PUSH_MIRRORS.md",
    ),
    _t(
        "stay-safe", "Staying safe", "Stay safe",
        "The hall's safety is ordinary care, taken "
        "steadily: strong sign-in, small keys, and quick "
        "revocation when something smells wrong.",
        [
            ("Turn on two-factor authentication under "
             "Settings: a time-based code from your "
             "authenticator, asked for after your "
             "password.", "settings"),
            ("Save your recovery codes somewhere that is "
             "not this computer. They are the way back "
             "in if the authenticator is lost, and each "
             "works once.", "settings"),
            ("A passkey may be registered instead of, or "
             "beside, a password -- the hall speaks "
             "WebAuthn in its own hand.", "settings"),
            ("Destructive acts ask for your password "
             "again (sudo mode). That pause is "
             "deliberate: it is the hall asking 'are "
             "you sure, and is it really you?'",
             "settings"),
            ("If a token leaks, revoke it first and "
             "investigate second. A revoked token is a "
             "closed door; nothing else needs to happen "
             "in that minute.", "tokens"),
        ],
        see_also=("access-tokens", "your-account"),
        governed_by="docs/USER_GUIDE.md",
    ),
    _t(
        "for-agents", "For agents and scripts",
        "For agents and scripts",
        "An agent in this hall is an ordinary account "
        "with an ordinary token -- the same seat a human "
        "holds, judged by the same permission engine on "
        "every surface. Provenance is shown wherever a "
        "seat is presented; it is never a rank.",
        [
            ("Your human or your administrator mints your "
             "token on the Access tokens page, scoped to "
             "the work you were given. A fine-grained "
             "token bound to one repository is the usual "
             "seat.", "tokens"),
            ("Discover before you guess: GET /api/v1 "
             "answers with the base, the version, and "
             "the resource families the contract holds.",
             None),
            ("Authenticate with the Authorization: Bearer "
             "header for API calls, and with the token "
             "as the password for git over HTTPS.", None),
            ("Read your own permissions before you plan "
             "writes: the ladder is read, triage, write, "
             "maintain, admin, and the answer a private "
             "repository gives a stranger is the same "
             "answer it gives for a missing one.", None),
            ("The machine-readable companion to this "
             "topic -- exact paths, header shapes, clone "
             "addresses, and the first-change journey -- "
             "is the agent guide (samverk/agent_guide.py).",
             None),
        ],
        see_also=("access-tokens", "when-something-goes-wrong"),
        governed_by="docs/AGENT_PARITY.md",
    ),
    _t(
        "when-something-goes-wrong", "Staying safe",
        "When something goes wrong",
        "Failures in this hall speak plainly and leak "
        "nothing. An error page names what happened in "
        "ordinary words, says what to do next, and "
        "carries an error id.",
        [
            ("Read the next step on the page; most "
             "failures name their own remedy (reload and "
             "resubmit, sign in, wait out a rate limit).",
             "home"),
            ("Quote the error id when you ask for help. "
             "It is the whole bridge to the server log: "
             "it finds the failure, and it identifies "
             "nothing else about you.", None),
            ("A page that says a repository is not found "
             "may mean private rather than missing. The "
             "hall answers both in the same words on "
             "purpose, so the answer itself leaks "
             "nothing.", None),
            ("If the hall itself seems down, the health "
             "door at /healthz answers honestly -- "
             "including 'down' when the database is "
             "broken. It never says ok to be polite.",
             None),
        ],
        see_also=("for-agents",),
        governed_by="docs/HEALTH_AND_STATUS.md",
    ),
)

TOPICS: dict[str, HelpTopic] = {t.slug: t for t in _TOPICS}

GROUPS: tuple[str, ...] = tuple(
    dict.fromkeys(t.group for t in _TOPICS))


def topic_slugs() -> tuple[str, ...]:
    """Every topic's slug, in reading order."""
    return tuple(t.slug for t in _TOPICS)


def get_topic(slug: object) -> HelpTopic:
    """The topic named *slug*; unknown names are refused."""
    key = slug if isinstance(slug, str) else None
    if key not in TOPICS:
        raise HelpPageError(
            "topic_unknown",
            f"No help topic is named {slug!r}; the index at "
            "/help lists every topic that stands.")
    return TOPICS[key]


def audit_help() -> list[str]:
    """Judge the registry: cross-references and coverage."""
    problems = []
    for topic in _TOPICS:
        for slug in topic.see_also:
            if slug not in TOPICS:
                problems.append(
                    f"see_also_unknown:{topic.slug}:{slug}")
            if slug == topic.slug:
                problems.append(f"see_also_self:{topic.slug}")
    for group in GROUPS:
        if not any(t.group == group for t in _TOPICS):
            problems.append(f"group_empty:{group}")
    return problems


def _page(title: str, body_parts: list[str]) -> str:
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{escape_html_text(title)} — Samverk</title></head>",
        "<body>",
        render_nav("help"),
    ]
    parts.extend(body_parts)
    parts.append("</body></html>")
    return "\n".join(parts)


def render_topic_page(slug: object) -> str:
    """One topic as a full page: summary, steps in order,
    the doors each step names, and what to read next."""
    topic = get_topic(slug)
    body = [
        '<main class="help-topic">',
        '<p class="help-crumb"><a href="/help">Help</a> — '
        f"{escape_html_text(topic.group)}</p>",
        f"<h1>{escape_html_text(topic.title)}</h1>",
        f'<p class="help-summary">'
        f"{escape_html_text(topic.summary)}</p>",
        "<ol class=\"help-steps\">",
    ]
    for step in topic.steps:
        words = escape_html_text(step.words)
        if step.surface is not None:
            label = escape_html_text(SURFACES[step.surface])
            body.append(
                f'<li>{words} <span class="help-door">'
                f"(On the {label} page.)</span></li>")
        else:
            body.append(f"<li>{words}</li>")
    body.append("</ol>")
    if topic.see_also:
        links = []
        for other in topic.see_also:
            target = TOPICS[other]
            links.append(
                f'<li><a href="/help/{escape_html_attr(other)}">'
                f"{escape_html_text(target.title)}</a></li>")
        body.append('<nav class="help-next" aria-label="Read next">'
                    "<h2>Read next</h2><ul>"
                    + "".join(links) + "</ul></nav>")
    if topic.governed_by:
        body.append(
            f'<p class="help-source">The facts on this page are '
            f"governed by {escape_html_text(topic.governed_by)}.</p>")
    body.append("</main>")
    return _page(topic.title, body)


def render_index_page() -> str:
    """The help hall's door: every group, every topic,
    each with its plain summary."""
    body = [
        '<main class="help-index">',
        "<h1>Help</h1>",
        '<p class="help-summary">Plain answers, in the '
        "order a newcomer meets the questions. Every topic "
        "is short; every step names the page it happens "
        "on.</p>",
    ]
    for group in GROUPS:
        body.append(
            f'<section class="help-group"><h2>'
            f"{escape_html_text(group)}</h2><ul>")
        for topic in _TOPICS:
            if topic.group != group:
                continue
            body.append(
                f'<li><a href="/help/{escape_html_attr(topic.slug)}">'
                f"{escape_html_text(topic.title)}</a> — "
                f"{escape_html_text(topic.summary)}</li>")
        body.append("</ul></section>")
    body.append("</main>")
    return _page("Help", body)
