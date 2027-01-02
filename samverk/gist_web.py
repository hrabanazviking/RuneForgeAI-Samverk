"""Gist web editor (S-278).

Roadmap S-278: Gist create and edit -- web editor,
public or secret (unlisted-but-linkable, honestly
named -- "secret" gists are not private and the UI
says so).

This slice is the creating and editing face over
S-277's model (`samverk/gists.py`: `GistStore`).
The store stays the only writer: every save here is
`GistStore.create_gist` / `update_gist`, every read
is `get_gist` / `list_files` / `read_file` /
`list_gists`, so the one filename law, the file-set
law, the expected-tip conflict (`gist_conflict`)
and the owner-only write doors are inherited whole
and never re-judged.

The laws:

- **The choice, in honest words.** The create and
  edit forms offer exactly the store's two
  visibilities as radio choices, each labelled with
  the store's own words (`PUBLIC_WORDS` /
  `SECRET_WORDS`): public means anyone can find and
  read the gist; secret means unlisted but **not
  private** -- anyone who has the link can read it.
  No face anywhere in this slice calls a secret
  gist private, hidden-from-readers, or protected,
  and the standing view of a secret gist repeats
  the warning, so the honesty is not only at the
  moment of choosing. The form's offered default is
  public, matching the store's create default.
- **Create.** A signed-in user creates a gist from
  the editor: one description, the visibility
  choice, and one or more files, each a name and a
  text body. The editor's file list is a list of
  (name, body) pairs -- a form may carry two rows
  with colliding names, and the collision reaches
  the store as a mapping with a case-insensitive
  duplicate only if the rows truly name one file;
  two rows naming the same file (case-insensitively)
  are refused here as `file_duplicate` before the
  store is asked, so no row is ever silently
  dropped. An anonymous visitor is refused
  `permission_denied` by the store, unchanged.
- **Edit.** The edit face loads the standing gist
  whole: description, visibility, and every file's
  standing body, together with the tip the editor
  read (`expected_oid`). A save names the full
  standing file set -- a file the editor removes
  is removed by the save's one new revision, in
  the open, exactly as the store's update law
  states -- plus any description or visibility
  change as metadata. A gist that moved under the
  editor answers `gist_conflict` and the draft is
  refused whole, never merged silently. Changing
  only the description or only the visibility
  writes no revision (the store's metadata act).
- **View.** The standing view shows the one
  description, the visibility in its honest words,
  and every file's body as escaped text. Reading
  is the store's S-278 read law: public and secret
  alike are readable by link, by anyone; the view
  of a secret gist carries the not-private warning
  on its face.
- **Rendering.** Everything a user supplied
  (descriptions, file names, file bodies) reaches
  the page only through S-010's escaping seam, in
  text and in attribute places alike; file bodies
  render as plain escaped text in a <pre>, never
  through a markup pipeline, so a gist holding
  HTML shows that HTML as text.

- **Fork and star (S-279).** The view carries the
  gist's live star and fork counts and the viewer's
  own star state from the store's summary; the fork
  and star doors here are thin passes to
  `GistStore.fork_gist` / `star` / `unstar`, so the
  clone-copies-history law, the S-222 star semantics
  and every refusal shape are inherited whole.

Gist acts carry no verb of their own in the frozen
taxonomy vocabulary and are not witnessed (S-277's
law, unchanged): no new taxonomy event -- 133
stand (33 auth / 87 repo / 13 admin). The editor
stores nothing of its own; the visibility choice
is migration 109's column, fork provenance and
stars are migration 110's, and the schema stands
at 110.

- **Comments (S-280).** The gist view carries the
  gist's live conversation and its count, from
  ``samverk/gist_comments.py`` -- S-123's machinery
  reused, not duplicated. The comment doors here
  are thin passes to `GistCommentStore`, so the one
  body law, the visible edit history, the tombstone
  deletion and the author/owner/admin hands are
  inherited whole; comment bodies and author names
  reach the page only through S-010's escaping
  seam. Comments are migration 111's tables, and
  the schema stands at 111. Gist acts remain
  unwitnessed: 133 events stand.

- **Embedding (S-281).** The gist view carries the
  gist's embed panel: the default HTML snippet from
  ``samverk/gist_embed.py`` in a read-only text area,
  ready to paste into a blog or a Samtal post. The
  embed doors here are thin passes to
  `GistEmbedStore`, so the script-free, iframe-free
  by default, CSP-safe forms, the judged base, the
  pinned-revision and single-file choices and every
  refusal shape are inherited whole. Embedding
  stores nothing and changes no schema: the schema
  stands at 111. Gist acts remain unwitnessed: 133
  events stand.
"""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .accounts import AccountStore, User
from .audit import AuditLog
from .escaping import escape_html_attr, escape_html_text
from .gist_comments import (
    GistComment, GistCommentEdit, GistCommentStore,
    render_gist_comments,
)
from .gist_embed import GistEmbedStore, render_embed_panel
from .gists import (
    PUBLIC_WORDS, SECRET_WORDS, VISIBILITY_PUBLIC,
    VISIBILITY_SECRET, Gist, GistError, GistFile,
    GistStore, visibility_words,
)

__all__ = [
    "GistEditView", "GistView", "GistWeb", "GistWebError",
    "editor_files_to_mapping", "render_gist_create_form",
    "render_gist_edit_form", "render_gist_list_page",
    "render_gist_view_page",
]


class GistWebError(ValueError):
    def __init__(self, reason: str, message: str = ""):
        super().__init__(message or reason)
        self.reason = reason


def _web_error(exc: GistError) -> GistWebError:
    return GistWebError(exc.reason, str(exc))


def editor_files_to_mapping(
        pairs: object) -> dict[str, str]:
    """The editor's file rows, judged as a set: a list
    of (name, body) pairs becomes the store's mapping.
    Two rows naming one file case-insensitively are
    refused `file_duplicate` -- no row is dropped in
    silence. Anything that is not a list of pairs is
    `file_invalid`; the store judges the rest."""
    if not isinstance(pairs, (list, tuple)):
        raise GistWebError(
            "file_invalid", "A gist file body is text.")
    out: dict[str, str] = {}
    seen: set[str] = set()
    for pair in pairs:
        if (not isinstance(pair, (list, tuple))
                or len(pair) != 2):
            raise GistWebError(
                "file_invalid", "A gist file body is text.")
        name, body = pair
        if not isinstance(name, str) or not isinstance(body, str):
            raise GistWebError(
                "file_invalid", "A gist file body is text.")
        key = name.strip().lower()
        if key in seen:
            raise GistWebError(
                "file_duplicate",
                f"Two gist files share the name {name!r} "
                "(file names are judged case-insensitively).")
        seen.add(key)
        out[name] = body
    return out


@dataclass(frozen=True)
class GistView:
    gist: Gist
    files: tuple[GistFile, ...]   # standing bodies, name order
    can_edit: bool                # viewer owns it (or is admin)
    star_count: int = 0           # live (S-279)
    fork_count: int = 0           # live (S-279)
    my_starred: bool = False      # viewer's own star (S-279)
    comments: tuple[GistComment, ...] = ()   # live (S-280)
    comment_count: int = 0                   # live (S-280)
    comment_authors: dict = None             # id -> name (S-280)
    embed_snippet: str = ""                   # default HTML (S-281)

    def __post_init__(self):
        if self.comment_authors is None:
            object.__setattr__(self, "comment_authors", {})


@dataclass(frozen=True)
class GistEditView:
    gist: Gist
    files: tuple[GistFile, ...]   # standing bodies, name order
    expected_oid: str | None      # the tip the editor read


class GistWeb:
    """The gist editor face over one `GistStore`."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        data_root: Path,
        accounts: AccountStore,
        gists: GistStore | None = None,
        comments: GistCommentStore | None = None,
        embeds: GistEmbedStore | None = None,
        audit: AuditLog | None = None,
        time_fn: Callable[[], float] = time.time,
    ):
        self._accounts = accounts
        self._gists = gists or GistStore(
            conn, data_root, accounts, audit=audit,
            time_fn=time_fn)
        self._comments = comments or GistCommentStore(
            conn, data_root, accounts, gists=self._gists,
            audit=audit, time_fn=time_fn)
        self._embeds = embeds or GistEmbedStore(
            conn, data_root, accounts, gists=self._gists,
            audit=audit, time_fn=time_fn)

    def _call(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except GistError as exc:
            raise _web_error(exc) from None

    # -- create --------------------------------------

    def create_gist(self, actor: User | None,
                    description: object, visibility: object,
                    pairs: object, *,
                    message: object = None) -> Gist:
        """Create from the editor: the (name, body) rows
        become the store's file mapping, the choice is
        the store's judged visibility."""
        files = editor_files_to_mapping(pairs)
        return self._call(
            self._gists.create_gist, actor, description,
            files, message=message, visibility=visibility)

    # -- read -----------------------------------------

    def view_gist(self, viewer: User | None,
                  gist_id: object) -> GistView:
        gist = self._call(self._gists.get_gist, viewer, gist_id)
        files = tuple(
            self._call(self._gists.read_file, viewer, gist.id, f.name)
            for f in self._call(
                self._gists.list_files, viewer, gist.id))
        can_edit = (viewer is not None
                    and (viewer.id == gist.owner_id
                         or viewer.is_admin))
        summary = self._call(
            self._gists.star_summary, viewer, gist.id)
        comments = tuple(self._call(
            self._comments.list_comments, viewer, gist.id))
        authors: dict[int, str] = {}
        for comment in comments:
            if comment.author_id not in authors:
                user = self._accounts.get_by_id(comment.author_id)
                authors[comment.author_id] = (
                    user.username if user is not None
                    else f"user {comment.author_id}")
        return GistView(
            gist=gist, files=files, can_edit=can_edit,
            star_count=summary.star_count,
            fork_count=summary.fork_count,
            my_starred=summary.my_starred,
            comments=comments, comment_count=len(comments),
            comment_authors=authors,
            embed_snippet=self._call(
                self._embeds.snippet, viewer, gist.id))

    def list_gists(self, viewer: User | None,
                   owner: object) -> list[Gist]:
        return self._call(self._gists.list_gists, viewer, owner)

    # -- fork and star (S-279) -------------------------

    def fork_gist(self, actor: User | None, gist_id: object,
                  *, visibility: object = None) -> Gist:
        """Fork from the web face: the store's clone,
        provenance and refusal shapes, unchanged."""
        return self._call(
            self._gists.fork_gist, actor, gist_id,
            visibility=visibility)

    def star_gist(self, actor: User | None,
                  gist_id: object) -> Gist:
        self._call(self._gists.star, actor, gist_id)
        return self._call(self._gists.get_gist, actor, gist_id)

    def unstar_gist(self, actor: User | None,
                    gist_id: object) -> Gist:
        self._call(self._gists.unstar, actor, gist_id)
        return self._call(self._gists.get_gist, actor, gist_id)

    # -- comments (S-280) ------------------------------

    def list_comments(self, viewer: User | None,
                      gist_id: object) -> list[GistComment]:
        return self._call(
            self._comments.list_comments, viewer, gist_id)

    def add_comment(self, actor: User | None, gist_id: object,
                    body: object) -> GistComment:
        return self._call(
            self._comments.add_comment, actor, gist_id, body)

    def edit_comment(self, actor: User | None, gist_id: object,
                     comment_id: object,
                     body: object) -> GistComment:
        return self._call(
            self._comments.edit_comment, actor, gist_id,
            comment_id, body)

    def delete_comment(self, actor: User | None, gist_id: object,
                       comment_id: object) -> GistComment:
        return self._call(
            self._comments.delete_comment, actor, gist_id,
            comment_id)

    def comment_edits(self, viewer: User | None, gist_id: object,
                      comment_id: object) -> list[GistCommentEdit]:
        return self._call(
            self._comments.edits_for, viewer, gist_id, comment_id)

    def comment_count(self, viewer: User | None,
                      gist_id: object) -> int:
        return self._call(
            self._comments.comment_count, viewer, gist_id)

    # -- embedding (S-281) -----------------------------

    def embed_snippet(self, viewer: User | None,
                      gist_id: object, **kwargs) -> str:
        return self._call(
            self._embeds.snippet, viewer, gist_id, **kwargs)

    def embed_document(self, viewer: User | None,
                       gist_id: object, **kwargs) -> str:
        return self._call(
            self._embeds.embed_document, viewer, gist_id,
            **kwargs)

    # -- edit ------------------------------------------

    def edit_view(self, actor: User | None,
                  gist_id: object) -> GistEditView:
        """The editor's load: only a writer may open the
        editor -- a non-owner signed-in user is refused
        permission_denied here, not merely at the save."""
        gist = self._call(self._gists.get_gist, actor, gist_id)
        if not (actor is not None
                and (actor.id == gist.owner_id or actor.is_admin)):
            raise GistWebError(
                "permission_denied",
                "Only the gist's owner can change this gist.")
        files = tuple(
            self._call(self._gists.read_file, actor, gist.id, f.name)
            for f in self._call(
                self._gists.list_files, actor, gist.id))
        return GistEditView(
            gist=gist, files=files, expected_oid=gist.head_oid)

    def save_gist(self, actor: User | None, gist_id: object, *,
                  description: object = None,
                  visibility: object = None,
                  pairs: object = None,
                  message: object = None,
                  expected_oid: object = None) -> Gist:
        """Save from the editor. `pairs` names the full
        standing file set (None leaves the files as
        they stand); description and visibility ride
        as the store's metadata acts."""
        files = (editor_files_to_mapping(pairs)
                 if pairs is not None else None)
        return self._call(
            self._gists.update_gist, actor, gist_id,
            description=description, files=files,
            message=message, expected_oid=expected_oid,
            visibility=visibility)


# -- rendering -------------------------------------------


def _visibility_radios(selected: str) -> str:
    pub = ' checked' if selected == VISIBILITY_PUBLIC else ''
    sec = ' checked' if selected == VISIBILITY_SECRET else ''
    return (
        '<fieldset class="gist-visibility-choice">'
        '<legend>Visibility</legend>'
        f'<label><input type="radio" name="visibility" '
        f'value="public"{pub}> '
        f'{escape_html_text(PUBLIC_WORDS)}</label>'
        f'<label><input type="radio" name="visibility" '
        f'value="secret"{sec}> '
        f'{escape_html_text(SECRET_WORDS)}</label>'
        '</fieldset>')


def render_gist_create_form() -> str:
    """The create form: one description, the honest
    visibility choice (public offered first and
    selected, the store's default), and file rows of
    name + body."""
    return (
        '<form class="gist-create" method="post" action="/gists">'
        '<h1>New gist</h1>'
        '<label>Description <input type="text" '
        'name="description"></label>'
        + _visibility_radios(VISIBILITY_PUBLIC)
        + '<div class="gist-file-row">'
        '<label>File name <input type="text" '
        'name="filename"></label>'
        '<textarea name="content" rows="10" cols="80"></textarea>'
        '</div>'
        '<button type="submit">Create gist</button>'
        '</form>')


def render_gist_edit_form(view: GistEditView) -> str:
    """The edit form: the standing description, the
    standing visibility choice in its honest words,
    every standing file as a name + body row, and the
    tip the editor read carried as the expected oid,
    so the save meets the store's conflict law."""
    gist = view.gist
    expected = (
        f'<input type="hidden" name="expected_oid" value="'
        f'{escape_html_attr(view.expected_oid)}">'
        if view.expected_oid else '')
    rows = ''.join(
        '<div class="gist-file-row">'
        f'<label>File name <input type="text" name="filename" '
        f'value="{escape_html_attr(f.name)}"></label>'
        f'<textarea name="content" rows="10" cols="80">'
        f'{escape_html_text(f.content)}</textarea></div>'
        for f in view.files)
    return (
        f'<form class="gist-edit" method="post" '
        f'action="/gists/{gist.id}/edit">'
        f'<h1>Edit gist {gist.id}</h1>'
        f'{expected}'
        f'<label>Description <input type="text" '
        f'name="description" value="'
        f'{escape_html_attr(gist.description)}"></label>'
        + _visibility_radios(gist.visibility)
        + rows
        + '<label>Commit message <input type="text" '
        'name="message"></label>'
        '<button type="submit">Save gist</button>'
        '</form>')


def render_gist_view_page(view: GistView) -> str:
    """One gist for reading: the one description, the
    visibility in its honest words (a secret gist's
    not-private warning stands on its face), and every
    file body as escaped plain text."""
    gist = view.gist
    star_word = ("starred by you" if view.my_starred
                 else "not starred by you")
    desc = escape_html_text(gist.description)
    words = escape_html_text(visibility_words(gist.visibility))
    sections = ''.join(
        f'<section class="gist-file" data-file="'
        f'{escape_html_attr(f.name)}">'
        f'<h3>{escape_html_text(f.name)}</h3>'
        f'<pre>{escape_html_text(f.content)}</pre></section>'
        for f in view.files)
    edit = (f'<p class="gist-edit-link"><a href="/gists/'
            f'{gist.id}/edit">Edit this gist</a></p>'
            if view.can_edit else '')
    return (
        '<!DOCTYPE html>'
        '<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Gist {gist.id} \u2014 Samverk</title></head>'
        '<body>'
        f'<h1>Gist {gist.id}</h1>'
        f'<p class="gist-owner">by '
        f'{escape_html_text(gist.owner)}</p>'
        f'<p class="gist-description">{desc}</p>'
        f'<p class="gist-visibility">{words}</p>'
        f'{sections}'
        f'<p class="gist-revisions">{gist.revision_count} '
        f'revision(s)</p>'
        f'<p class="gist-stars">Stars: {view.star_count} '
        f'({star_word})</p>'
        f'<p class="gist-forks">Forks: {view.fork_count}</p>'
        f'{edit}'
        f'<h2>Comments</h2>'
        f'<p class="gist-comments-count">Comments: '
        f'{view.comment_count}</p>'
        + render_gist_comments(
            list(view.comments), view.comment_authors)
        + render_embed_panel(view.embed_snippet)
        + '</body></html>')


def render_gist_list_page(owner: str, gists: list[Gist]) -> str:
    """An owner's listed gists as the viewer may see
    them (the store already judged which list): each
    gist named with its visibility, honestly."""
    if not gists:
        items = ('<p class="empty">No gists listed. A secret '
                 'gist is unlisted: it does not appear here '
                 'for anyone but its owner.</p>')
    else:
        items = '<ul>' + ''.join(
            f'<li data-gist="{g.id}">'
            f'<a href="/gists/{g.id}">'
            f'{escape_html_text(g.description)}</a> '
            f'[{escape_html_text(g.visibility)}] '
            f'({g.revision_count} revision(s))</li>'
            for g in gists) + '</ul>'
    return (
        '<!DOCTYPE html>'
        '<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape_html_text(owner)} \u2014 gists \u2014 '
        'Samverk</title></head><body>'
        f'<h1>Gists \u2014 {escape_html_text(owner)}</h1>'
        f'{items}</body></html>')
