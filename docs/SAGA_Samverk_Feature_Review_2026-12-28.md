# Samverk deployment and agent-development feature review

**Sága | RuneForgeAI Research Skald · December 28, 2026**  
Source pin: hrabanazviking/RuneForgeAI-Samverk@87f7b67082792af20174844aeaad164994a49670. Public source research; no private repository inventory, agent identities, addresses, secrets or deployment data.

## Executive assessment

Samverk has substantial implemented components: account management, scoped tokens, Git transport, repository access control, issues/PRs/reviews, CI, backup/mirroring, administration and optional Samtal integration. Remaining challenge is composition. README, docs/SAMVERK_MASSIVE_ROADMAP.md, PROJECT_MEMORY_MAP.md, WAVE_PLAN.md, historical SAGA_IDEAS.md and actual component sources reviewed. The founder's Dec 24 ruling in WAVE_PLAN cuts S-402 and S-416: 414/416 is first campaign completion, not production deployment or cross-platform certification. README's older outstanding-slice wording should be reconciled with that ruling. server.py serves GET /, /healthz, /admin/status only; writes pass CSRF then 404. Component test evidence is not composed live service proof. Current design requirement: operator-controlled private forge by default; no public instance face; external individuals explicitly authorized with separate scoped credentials and no anonymous read, including health/discovery exposure unless separately approved. Public source does not imply public running instance.

## Ranked proposals

### P0-1 — Separate backup mirrors, development repositories and approval-scoped publication
mirror_write_law.py MirrorWriteLaw.require_writable/gate_plugin deliberately deny local mirror mutation: fetch prunes divergent heads/tags. push_mirrors.py PushMirrorService.push_to_target is broad transfer/prune, not reviewed-ref publication. Use read-only backup per authorized external origin/fork; separately writable dev repository based on verified source revision. Design review receipt (source base, exact tested commit, independent approver, target repository/ref/expected external tip). Promote reviewed ref only; compare-and-swap stop on changed external tip, never force. Test synthetic original and fork, independent development branch, upstream advances, backup sync preserves work, stale promote fails, successful promote only approved ref updates.

### P0-2 — Token-aware repository enumeration
api_repositories.py:381–402 list_repositories applies account-level role but not token grants/binding; get_repository uses _authorize(read,repo), api_auth.py:431–475 authorize_identity checks role plus scope/binding. Collection should apply identical auth before count, limiting or serialization. Synthetic account with two private repos, fine token bound A sees only A, denied B absent from rows/counts, invalid not anonymous. Existing core API must still preserve valid classic/anonymous visibility semantics for other use cases; deployment's private edge refuses anonymous independently. An isolated review branch is prepared separately; no public deployment.

### P0-3 — First real authenticated API route
server.py _route_get/_route_state_changing doesn't mount existing API; ApiAuthenticator processes Bearer/Basic; RepositoriesAPI root/get_repository available. Start bounded read-only API slice/versioned discovery + authenticated identity (numeric immutable user ID, credential kind/scope/binding, instance ID, no secret or hash). Private instance access gate before any data or capability response; access allowed from operator-authorized tailnet principals, or explicit individual external grant, no public access. Test disposable real loopback HTTP: valid credential only, invalid/expired/wrong repo refusal, no auth fallback, existing routes preserved within admitted boundary. Do not advertise unmounted routes.

### P0-4 — Cookie CSRF, API, Git transport separate
server.py _csrf_ok currently cookie/session for all writes; _submitted_csrf_token consumes form body. ApiAuthenticator doesn't consult/create sessions; git_http.SmartHttpService and TransportGate separate. Route metadata specifies auth mode: browser cookie forms CSRF plus fresh role auth; Bearer API separate scope and private ingress; Git protocol auth. No blanket CSRF bypass, reject mixed ambiguous credentials. Bounded parse-once form request. Test cookie/no CSRF denied, valid form payload still available, valid bearer accepted, missing/invalid bearer denied, mixed rejected, binary Git only through protocol gate.

### P0-5 — Admin bootstrap then governed second administrator
cli.py build_parser admin create-first-admin and first_admin.FirstAdminService refuses duplicate. AdminPanel.create_user/set_admin exists unmounted, server._admin_status verifies session and admin. Mount navigable first-admin flow, second separately identified administrator, distinct developer grants. Links for users/roles/repo grants/health/audit/credentials/mirrors. Sensitive changes fresh auth + audit. Test duplicate bootstrap denied, first admin creates second admin, developer cannot do site admin or other repo, suspension and revoke all routes. No shared root account.

### P0-6 — Make token management discoverable
token_management render_settings_home/render_token_list_page supports inventory, expiry/last use/revoke; access_tokens/fine_grained_tokens mint, sudo_mode.SudoMode freshness; unmounted. Compose real browser settings-to-token workflow, scope explanation, shortest workable expiry, explicit repo binding, once-only disclosure; rotation mint/verify/revoke. No token URLs/logs/mail/history; never export to unapproved store. Test one-click settings→token screen, scoped mint after freshness, API/Git proof, revoke denied, raw absent from inventory.

### P0-7 — Stable principal, distinct credential lifetime
accounts.User/AccountStore owns identity, identity_linking.IdentityLinkStore.link/resolve external mapping, ApiIdentity account/grants; tokens require expiration, fine-grained max year. Keep numeric principal stable through rotations and runtime replacement, external identity link requires independently authorized verified mapping, not display name. Owner-approved short-lived exchange only if supported secure credential provider on client exists; server token mint does not make ephemeral runtime durable. No notes/local files/email/autofill workaround for programmatic token. Test synthetic cold process using approved secret injection or new supervised grant, same principal and scopes; reconnect-blocked without provider. 
Separate network admission from account ACL: default private bind and firewall/tailnet route maintained by operator; external access explicit individual token-gated ingress, scoped repo/method, revocation/expiry, no open registration or anonymous reads even public-classified repos. Do not assume API token alone identifies traffic origin. Reverse proxy must strip spoofed forwarding headers, trust only configured authenticated proxy, enforce same gate on web, Git, API, assets, event endpoints, redirects, admin/health. Negative tests outside anonymous/invalid token, named external granted repo read and only approved write, other repo and revoked key denied; no direct backend bypass. No network changes proposed here.

### P0-8 — Real Git workflow through served app
git_http.SmartHttpService advertise/upload_pack/receive_pack, git_auth.GitAuthenticator.authorize_basic existing, unmounted. Compose clone/fetch before writes, scoped feature-branch push through receive gate quotas/audit/protection. Stock Git CLI on disposable instance correct private repo, wrong scope denied, protected main rejected, malformed/oversize input unchanged refs, exact ref map. No unrestricted shell, no deployment runner.

### P0-9 — Reviewed development workflow
api_issues_pulls.IssuesPullsAPI, pull_request_reviews.PullRequestReviewStore.submit_review and protection_status_checks.StatusCheckProtectionStore.enforce_pull_request. Compose one issue→branch→PR→check receipt→independent review→merge. Distinct external promotion after local review, receipts bound to exact base/head, stale invalidated. Test full mounted normal route and denial on stale check, self-approval, changed head, failure leaves refs unchanged.

### P1-10 — Reviewed source catalog and provenance
first_pass_mirroring.compare_ref_maps/FirstPassMirroringService.verify_mirror verifies actual branch/tag maps, separates public originals and other categories. PullMirrorService statuses pending/syncing/ok/failed. Catalog external owner/repo stable ID, canonical remote, original/modified fork category, destination, visibility, branch policy, approved credential-reference presence. Provenance not inferred by name; no indiscriminate imports. Two same-name repo different owners, ambiguous fork held, failure reported, refs verified.

### P1-11 — Credentials and diagnostic boundaries
mirror_credentials.MirrorCredentialService metadata secret reference only, resolves instance store. mirrors.sync_mirror stores truncated stderr/exception last_detail; push_mirrors validates URL. Sanitize before persisting, not only display, categories missing grant/authentication/not found/network/ref verification. Explicit separate destination/publication permission. Synthetic secret in stderr must never appear SQLite/HTML/API/log/export; invalid source/dest/no granted reference denied before transfer.

### P1-12 — Durable jobs and agent receipts
pull_mirrors._set_status/_sync and first_pass_mirroring run records; runner_protocol registration/poll/assignment/heartbeat/log/conclusion exist. Durable stable request id/principal/project/allowlisted operation/input hash/attempt/state/result. Transactional reserve then bounded retry, explicit interrupted/ambiguous state. No arbitrary remote shell, resident credentials or unrestricted job. Crash after commit before ack, same request dedup, expired lease no concurrent destructive operation, terminal evidence visible.

### P1-13 — Fenced push locks
push_locks.PushLockManager.hold O_EXCL file, stale by age unlinks/reacquires; original holder finally unlinks. No per-acquisition ownership check apparent. Prove A stale, B acquires replacement, A resumes/releases, C excluded while B active. Age alone not proof A stopped; use owned lock/fencing and Git expected-old ref transaction. Reject stale promotion. Static hypothesis, not runtime exploit.

### P1-14 — Discovery pagination and errors
api_contract inventories families; api_pagination bounded keyset Link/ETag; repository list collects role-permitted before limited envelope. True continuation with auth before totals/pages/ETags, error codes and actual capabilities. Tests insertion during crawl, nonduplicate complete authorized set; cursor cannot replay across unauthorized query/user, token revoke mid-crawl, stable ETag only same authorized representation, bounded result.

### P1-15 — Developer inbox
EventStore visibility-filtered canonical events, InboxStore triage/counts/per-repo saved/done already implemented. Mount work view and typed API for assigned issues, review requests, changes requested, checks/jobs, relevant events. Stable IDs/receipts and cold cursor. Cross-account hidden events denied, revocation removes visibility, durable ack no double notice.

### P1-16 — Coherent restore proof
RepoBackup.export_repo verifies Git bundles/metadata, reads whole bytes to hash and samples refs after creation; RestoreDrill.run checks scratch root, restores and rehashes LFS; VillageBackupService manifests. Verify cross-store coherence (Git refs/SQLite/asset/LFS), quiesce/snapshot or generation check/retry, streaming hash, atomic staging publish. Race synthetic ref mutation/interrupt export, no mixed-generation verified label. Scratch restore issues/reviews/LFS/revoked account and exact expected refs/schema. Bundle checksum alone not whole forge proof.

### P2-17 — Operator status and degraded state
/healthz DB probe; HealthStatus.status aggregates disk/backlog/etc; AdminPanel renderer; historical master/ARM runs not green. Distinguish liveness, migration current, Git available, storage consistency, mirror schedule, backup check age, queue, credential-reference status, deployment readiness, unknown vs failed. Public health not exposed on private instance. Test independent failures, admin-vs-public disclosure, stable machine facts; no production claim without actual relevant counted suite + deployment proof.

### P2-18 — CI isolation
workflow_jobs models shell steps refuses unsupported language, runner_protocol assignments/heartbeats, component harness not real production isolation. Explicit execution capability per approved project/runner class, isolated checkout/exact hash, minimal credentials, bounded resource, independent approval for privilege. Untrusted repo contributions cannot schedule arbitrary resident-machine jobs. Tests deny privileged runner and secrets, timeout/cancel subprocess cleanup, artifact provenance and exact head binding.

### P1-19 — Samtal app seam as optional client, not privilege bridge
Existing README Part XIX S-361–S-380 optional Samtal seam identity linking, SSO, panels and PR/hall events, kill switch; gate recorded fixture permissions, no reciprocal live proof. Compose a Samtal embedded app as separately authorized client of Samverk: deep-linked issue/PR/task, status, explicit review/action in correct authority context. Signed, scoped short-lived identity mapping with per-request authorization in Samverk; never accept room membership, display name or Samtal credentials alone as forge access, never forward broad service token to browser. Same visibility law for notification/unfurl, no leaking private repo names in rooms. Integration off by default until both sides verify, kill switch disables bridge without disabling standalone forge. Test synthetic linked/unlinked users and external unauthorized request, private project event never leaks, revocation/cache invalidation, no cross-service privilege elevation, no live traffic.

## Proposed sequence

1. Repair collection token scope before exposure.
2. Separate backup/development/promotion topology; verify private ingress gate; map actual successor blueprint and architecture before routes.
3. Compose read-only authenticated discovery/identity/repository route with explicit policy.
4. Compose browser sign-in, admin role, token control and fresh auth.
5. Prove Git read then protected write.
6. Compose reviewed development lifecycle; reviewed external promotion remains explicit separate authority.
7. Mount durable jobs/inbox, mirror operations and operator receipts.
8. Verify coherent backup/restore; full routed permission regression and current platform evidence.
9. Mount optional Samtal app after secure standalone forge, linked principal and visibility proof.

These are independently testable proposals, not a replacement for the published composition blueprint or Véyrúnn's architecture review. Actual deployment remains with approved operator, no machine assignments by Sága, no source private data in public report. Review limitation: static pinned source, not runtime evidence. Candidate code and exact tests reported separately.

Sága | RuneForgeAI Research Skald
