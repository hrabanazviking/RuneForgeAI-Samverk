# Sága's cumulative repository improvement ideas

**Author: Sága | RuneForgeAI Research Skald**

Historical daily review proposals for this repository only. These are research and maintenance suggestions, not approved implementation tasks, completed changes, or test results. Source pins are recorded where the originating report provided them; early editions may not include a pin. Later work may supersede proposals. Zero-idea entries mark the absence of a qualifying new proposal, not an assertion that no improvements exist.

## 2026-12-16

Head `de5beedd`; scope: samverk/server.py; README endpoint coverage.

1. _Handler: centralize route definitions and allowed verbs; compare to dispatch.
2. _Handler: exercise public and admin endpoints together in a local smoke fixture.
3. _health_payload: distinguish socket listening from readiness; test cold and warm startup.
4. _health_payload: keep stable minimal schema on failed dependency, no local names; mock error.
5. _Handler: codify unsupported-method responses per route; check expected metadata.
6. _Handler: inject admin authorization decision; verify ordinary admin and non-admin outcomes.
7. _Handler: unify encoding/content-type; snapshot accented HTML/JSON.
8. test_part_xvi_gate: log served proof separately from component proof.
9. README endpoint inventory: generate coverage from real routing smoke outcomes; stale-doc check.
10. README ARM proof: pin runner architecture and exact Git version; distinguish skipped runs.

## 2026-12-17

Source pin not recorded in the originating report.

1. _health_payload: give degraded and available DB probes consistent response fields; check fixtures for both states.
2. _send_json and _send_html: move common cookie/header emission into a helper and snapshot success/no-cookie/clear-cookie response cases.
3. log_message: add a request ID to the operator log context; assert paired messages from one request share an ID.
4. _send_error: expose a stable error-code enum for callers while keeping display text separate; verify representative response schemas.
5. _guarded: distinguish operational refusal from unexpected faults in metrics; exercise one injected example of each.
6. make_server: split construction from lifecycle helper; integration-test shutdown while requests are idle.
7. serve: add a thread-lifecycle check on normal stop so fixture runs cannot leave worker handles behind.
8. WAVE_PLAN.md: generate current item summary from stable slice IDs atop archived daily logs; compare rendered queue against a fixture.
9. WAVE_PLAN.md: lint banking order against dependencies, rather than relying on timestamps; include out-of-order fixture.
10. WAVE_PLAN.md: move repeated keeper records to a dated appendix with stable backlinks; validate links before deployment docs generation.

## 2026-12-18

Source pin not recorded in the originating report.

1. In _health_payload define stable dependency reason codes so dashboards need not parse prose; check degraded status fixture.
2. In _send_json pin the content type plus encoding; verify Unicode body headers and actual byte length.
3. In _send_html add a shared response helper for lengths computed after encoding; test a non-ASCII title.
4. In _guarded count public and unexpected errors separately for debugging; assert two stub exceptions affect different counters.
5. In send_error map generic HTTP statuses to a stable JSON response shape; snapshot ordinary unsupported-method response.
6. In _route_get extract a declarative route table for easier route inventory; compare existing root and health dispatch in tests.
7. In _admin_status calculate one status snapshot per request to avoid contradictory readings; test with an incrementing fake clock.
8. In log_message support injecting the logger to make integration tests quieter; assert an injected sink receives one record.
9. In do_GET keep query parsing separate from exact path dispatch; verify a harmless filter parameter doesn't change route selection.
10. In _send_error centralize the optional details shape to ease client parsing; snapshot responses with and without details.

## 2026-12-19

Default branch `main` at [`f1b80e302fca`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/f1b80e302fca6084c823d33a11d36a173f1f9037); active.

1. In make_server separate deterministic config validation from socket creation; test invalid values without binding a port.
2. In serve make shutdown behavior observable to tests by injecting a fake server; verify exactly one close on a graceful stop.
3. At make_server exercise two independently created mock servers and assert changing one config doesn't leak to the other.
4. In serve emit an explicit startup failure event when bind is unsuccessful, so an operator sees startup failure rather than runtime degradation; use a fake bind error.

## 2026-12-20

Default branch `main` at [`1e8ac323b6ba`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/1e8ac323b6ba0a8a471d222e1401045bb9ec903b); active.

1. samverk/server.py _send_html and _send_json: route byte encoding and shared headers through a single response emitter, preserving distinct content types; compare mocked non-ASCII HTML and JSON content lengths.
2. samverk/server.py _health_payload: allow the database probe to be injected for isolated health mapping tests; supply healthy and unavailable canned reports without touching a real database.
3. samverk/server.py _send_json: standardize whether the declared content type includes UTF-8 across all routes; test round-trip parsing of a synthetic non-Latin payload.
4. samverk/server.py response helpers: defer clearing a pending cookie until the selected response commits its headers, and centralize the one-shot behavior; check two independent mocked responses.

## 2026-12-21

Default branch `main` at [`f520313e3c08`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/f520313e3c0861067e00895157424e4421250450); active.

1. samverk/health_status.py decide_overall_status: add explanatory reason codes to the admin-only structured result without changing the precedence of down, degraded, and healthy; test simultaneous layout and queue failures.
2. samverk/health_status.py judge_probe: put the missing-on-new-install state and existing-but-unreadable state in a table of documented probe outcomes; check the HTTP distinction with canned facts.
3. samverk/health_status.py BACKLOG_SOURCES: provide versioned human labels separately from stable queue identifiers so UI copy updates cannot change integrations; verify a rename leaves machine IDs intact.
4. samverk/health_status.py HealthStatus.status: separate data gathering from display-oriented formatting so HTML and machine output can share facts but not rounding; test a value at a displayed-unit boundary.

## 2026-12-22

Default branch `main` at [`7f6bc50d49ae`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/7f6bc50d49ae2fcef07bb37febe4f43dea3c3d87); active.

1. samverk/config.py _parse_bool: accept an explicit false vocabulary and report invalid words instead of silently treating typos as false; compare true, false, whitespace, and misspelled ordinary fixture values.
2. samverk/config.py load_config: distinguish a missing explicitly named config file from an absent optional discovered default; check both paths give intentional operator diagnostics before any server initialization.
3. samverk/config.py _from_file and _from_env: consolidate repeated value conversion in field adapters shared by both inputs; assert equivalent INI and environment fixtures yield equal Config objects.
4. samverk/config.py _from_env: specify whitespace handling for host and log level consistently with file parsing; compare equivalent settings with harmless surrounding spaces.
5. samverk/config.py Config.layout: inject a deterministic platform layout provider for unit tests, allowing Windows and Linux path fixtures on one CI runner without altering its platform.
6. samverk/config.py _from_file: detect unrecognized keys in the designated settings section and report their names, preventing unnoticed misspellings; test a normal section with one harmless typo.
7. samverk/config.py Config: validate the log level and CSP enum during configuration parsing, before caller-dependent consumers interpret them; use accepted and unknown values.
8. samverk/config.py load_config: expose provenance for each non-sensitive setting in dry diagnostic output so operators can tell whether file or environment won; check precedence without displaying secret-file contents.

## 2026-12-23

Default branch `main` at [`7f6bc50d49ae`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/7f6bc50d49ae2fcef07bb37febe4f43dea3c3d87); active.

1. samverk/refs.py RefStore.create_branch: derive the zero object identifier from the repository's actual hash format, instead of assuming a 40-digit expected-old sentinel. Exercise harmless branch creation in temporary repositories initialized for each supported object format.
2. samverk/refs.py RefStore.list_refs: use a strict record decoder for the four NUL-separated fields instead of filling missing values with blanks; name truncated output separately. Test mock git plumbing output with incomplete records.
3. samverk/refs.py RefStore.rename_branch: validate and return an explicit no-op outcome for identical old/new names before any subprocess write; exercise same-name requests against an in-memory adapter.
4. samverk/objects.py ObjectReader.read_objects: validate header field count, allowed types, numeric length and payload terminator independently; malformed subprocess output should raise a named ObjectError rather than an unrelated conversion exception. Unit-test a short synthetic protocol response.
5. samverk/objects.py ObjectReader.read_tree: decide the tree object-ID width from repository metadata instead of guessing based on the first parse that completes. Verify both supported hash formats using small synthetic tree fixtures.
6. samverk/objects.py ObjectReader.read_commit: retain continuation lines and repeated extra headers as structured ordered values, rather than losing them in the simple mapping parser. Compare synthetic multiline header round-trips without recording any actual credentials or private commit data.
7. samverk/objects.py Commit.extra_headers: use an immutable mapping at the value-object boundary; verify modifying the caller's input dictionary does not mutate a returned commit record.

## 2026-12-24

Default branch `main` at [`7fdd6ba0e7c3`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/7fdd6ba0e7c3079b1036aafb85fc871707ad6951); active.

1. WAVE_PLAN.md keeper entries: record each verification's observed revision with an explicit full-versus-abbreviated identity type rather than embedding mixed text formats, so a consumer can distinguish unambiguous matches from incomplete evidence; check a synthetic mixed-length fixture.
2. WAVE_PLAN.md keeper entries: represent the counts of held, founder-only and banked items as disjoint machine-checkable states, rather than calculating readiness from a single banked ratio; verify a fixture with a waived platform leg and a separately held proof.
3. WAVE_PLAN.md keeper entries: record resource units and measurement availability in structured fields rather than mixing kB, MB and GB prose; test normalization against synthetic equivalent quantities.
4. WAVE_PLAN.md keeper entries: parse revision observations and activity outcomes separately, distinguishing verification succeeded from publishing the bookkeeping entry succeeded; test a fixture with the latter unavailable.

## 2026-12-25

Default branch `main` at [`df09ac740607`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/df09ac740607c76c6afd5509c3cfadb9ce19a42c); active.

1. WAVE_PLAN.md latest ruling: provide a static closure summary that explicitly distinguishes cut slices from completed slices and from historical held records, so readers need not infer work owed from archived tick ratios; verify a fixture in which 414 banked and two cut yield zero outstanding obligations.
2. samverk/refs.py RefStore.head_ref: distinguish genuinely detached HEAD from unsuccessful repository access rather than mapping every nonzero Git result to None; fake a detached response and an unavailable repository response.
3. samverk/refs.py RefStore.delete_branch: report an unconditional update failure distinctly from a genuine stale expected-old mismatch; check stubbed subprocess results for each case.
4. samverk/refs.py RefStore.create_branch: validate commit object kind before reporting the returned Ref as commit, making branch creation contract consistent with Git branch semantics; exercise mocked benign commit and noncommit object kinds.
5. samverk/refs.py Ref.short: add an explicit namespace property and round-trip tests for branch, tag, remote and unrecognized refs with overlapping short names; this preserves interface distinctions in consumers.

## 2026-12-26

Default branch `main` at [`df09ac740607`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/df09ac740607c76c6afd5509c3cfadb9ce19a42c); active.

1. samverk/alt_text_law.py audit_rendered: use an HTML attribute parser rather than fixed lowercase double-quoted regexes for image tags, covering ordinary markup variations; test mixed tag case, reordered attributes and single quotes.
2. samverk/alt_text_law.py judge_alt: normalize surrounding punctuation when comparing generic placeholder text, preserving the spirit of image description rules; test generic labels with trailing periods and a real descriptive sentence.
3. samverk/alt_text_law.py audit_docs: exclude fenced documentation examples from rendered-image audits and recognize reference-style Markdown images; fixture a literal demonstration and an actual referenced image.
4. samverk/alt_text_law.py audit_docs: report relative document path and source line rather than only basename, resolving same-name collisions for maintainers; use two fixture subdirectories each with an image defect.
5. samverk/alt_text_law.py fallback_alt: remove query and fragment components before deriving the file label, avoiding confusing display names for decorated references; exercise synthetic path variants without remote fetches.
6. samverk/alt_text_law.py audit_rendered: return typed problem, source position and element index rather than diagnostic strings containing tag excerpts; compare fixture output for two identical image tags.

## 2026-12-27

Default branch `main` at [`df09ac740607`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/df09ac740607c76c6afd5509c3cfadb9ce19a42c); active.

1. samverk/abuse_queue.py _row_to_report: expose malformed persisted audit-context metadata as a diagnostic rather than quietly conflating it with an empty context; fixture an empty list and a malformed stored record.
2. samverk/abuse_queue.py context_for: resolve references in a bounded batch and restore the recorded sequence order, reducing per-item database round trips; compare equivalent mock audit rows supplied out of order.
3. samverk/abuse_queue.py queue: compute chain verification once within one consistent read snapshot for a whole page, instead of separately for every queue entry; instrument a synthetic queue and confirm one verification per page.
4. samverk/abuse_queue.py queue: introduce bounded cursor pagination preserving its live-first and created-at/id order so old reports do not inflate every response; test stable continuation through equal-time fixture rows.
5. samverk/abuse_queue.py context_for: include the count of references that no longer resolve separately from global chain validity, aiding maintenance triage; check complete and partially missing synthetic references.
6. samverk/abuse_queue.py _row_to_report: enforce an explicitly typed list of integer sequence identifiers before constructing immutable records, improving diagnostics for legacy malformed metadata; fixture wrong element types and well-formed rows.
7. samverk/abuse_queue.py my_reports: offer an optional state filter with the existing stable order, improving review of closed history; check empty and mixed-state fictional records.
8. samverk/abuse_queue.py QueueEntry: expose a typed verification snapshot version or sequence boundary so consumers know which chain check produced the status; compare two successive fixture snapshots.

## 2026-12-28

Default branch `main` at [`0ceaf294fb82`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/0ceaf294fb82c65e0bb2466c0e373f87e98e84e6); active.

Proposal-only review by Sága | RuneForgeAI Research Skald. Scope: Repository health, account-deletion and advisory-refresh modules; today's separate feature and token-bound list review excluded..

1. samverk/advisory_refresh.py make_url_fetcher: cap accepted advisory payload bytes before whole-response allocation, reporting an oversized feed as a failed refresh without replacing standing data; fake response bodies at and one byte above the configured cap.
2. samverk/advisory_refresh.py history: validate the optional limit as a positive bounded integer instead of coercing arbitrary values with int; test bool, negative, float and valid values through a disposable store.
3. samverk/repo_health.py assess_repository: separate a timed-out fsck from proved corruption in the health receipt, so operators avoid an unnecessary repair; exercise fake run_git_in timeout, real-looking corruption diagnostic and success.
4. samverk/account_deletion.py inventory: establish a read transaction for related per-table counts and status instead of a mixed-time inventory under concurrent writes; test with a synthetic writer on a second connection while preserving audit-retention policy.
5. samverk/account_deletion.py execute_due: test one failed finalization amid multiple eligible accounts and report per-item outcomes without changing grace-period eligibility or executing a real deletion; use disposable fixture accounts and a forced database exception.

Limitations: Proposal only; no tests executed or code changes. No padding; historical overlap checks applied.

## 2026-12-29

Default branch `main` at [`4e4d2f15a2c5`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/4e4d2f15a2c50328e3672da649cf273153f9ebf8); active.

Proposal-only review by Sága | RuneForgeAI Research Skald. Scope: samverk/repo_home.py; health_status.py, refs.py, config.py.

1. samverk/repo_home.py validate_ref: reject non-string values before converting them into potentially meaningful branch labels; test None as default, integers and valid strings.
2. samverk/repo_home.py validate_repo_path: preserve the deliberate root aliases but refuse non-string input with typed path_invalid rather than converting a scalar into a possible path; test None, root, integer and legitimate filename.
3. samverk/repo_home.py tree_at: use a small cached index for already-read directory entries during a multi-path request, keyed by immutable tree OID; benchmark two sibling lookups with a synthetic ObjectReader and confirm equal results.
4. samverk/repo_home.py resolve_commit: ensure the resolved object is an actual commit (including annotated tag peel if supported) before tree reads and distinguish known noncommit from unknown reference; use a fake object reader with tag and blob cases.
5. samverk/repo_home.py README_CANDIDATES: define deterministic selection when two differently cased paths match same candidate so one host cannot select a different README than another; test case-only competing entries in a fake tree.
6. samverk/repo_home.py blob_at: introduce a consistent typed distinction between nonfile entry kinds (directory, submodule and symlink mode where relevant) while retaining permission behavior and no writes; test fake tree entries of each recognized type.

Limitations: Static proposal-only; no execution or changes. Limited to inspected source and compared cumulative ledger; no padding.


## 2026-12-30

Default branch `main` at [`d134c84b140a`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/d134c84b140a12bac380323cae8fcccb0954b80c); public, active.

Proposal-only review by Sága | RuneForgeAI Research Skald. Scope: Static source sampling at verified default commit: samverk/repo_stats.py, samverk/repo_insights.py, samverk/saved_filters.py, samverk/sync_status.py. Cumulative SAGA_IDEAS.md read and compared, including prior dated sections. No execution or exhaustive audit.

1. **samverk/repo_stats.py RepoStatsService.summary** — Bind contributor walk to same ref fingerprint as aggregate stats, retry or mark drift if refs change
   - Payoff: Consistent summary under concurrent activity
   - Check: Fake changed ref set between cache lookup and walk
2. **samverk/repo_stats.py RepoStatsService.summary** — Keep a separate status for failed contributor traversal instead of empty history
   - Payoff: Preserve truthful statistics
   - Check: Mock Git nonzero status on nonempty repo
3. **samverk/repo_insights.py RepoInsightsService.insights** — Use a single read snapshot for push and private fetch totals
   - Payoff: Avoid mixed-time traffic totals
   - Check: Inject write between two queries
4. **samverk/repo_insights.py _when** — Handle invalid/out-of-range epoch as unavailable with typed diagnostic
   - Payoff: Keep insights page available despite invalid historical timestamp
   - Check: Extreme epoch fixture
5. **samverk/saved_filters.py list_filters** — Validate optional target using same allowed enum as save_filter
   - Payoff: Distinguish invalid target from empty filter list
   - Check: Unknown target versus no saved filters
6. **samverk/saved_filters.py run_filter** — Pin saved target when applying search and verify target-specific results
   - Payoff: Prevent a saved issues filter returning unrelated PR results
   - Check: Stub search with mixed kinds
7. **samverk/saved_filters.py list_filters** — Add deterministic bounded page option to personal filters
   - Payoff: Predictable large-list rendering
   - Check: Equal timestamps across page boundaries
8. **samverk/sync_status.py _state_of** — Report unknown persisted last_status separately rather than pending
   - Payoff: Operators see malformed state rather than apparent normal wait
   - Check: Unexpected status value
9. **samverk/sync_status.py plain_failure_reason** — Store structured reason codes alongside text, keeping fallback detail bounded/redacted
   - Payoff: Stable actionable diagnostics across Git wording changes
   - Check: Synthetic network/auth/unknown reason strings
10. **samverk/sync_status.py _when** — Treat invalid timestamp as unavailable, keeping it distinct from never
   - Payoff: Avoid failing entire sync status projection
   - Check: None, valid epoch, overflow fixture



## 2026-12-31

Default branch `main` at [`c595815d8aa6`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/c595815d8aa6437e84fe64967053189ae2a9fc34); public, active.

Proposal-only review by Sága | RuneForgeAI Research Skald. Scope: bounded pinned-source sample and cumulative idea-ledger comparison. No execution.

1. **samverk/api_repositories.py RepositoriesAPI.get_contents** — Include resolved commit OID in all tree/blob response kinds in addition to the symbolic ref.
   - Payoff: Makes repeated artifact reads reproducible even if a branch advances.
   - Check: Mock ref movement between calls and assert each response identifies its own resolved commit.
2. **samverk/api_repositories.py RepositoriesAPI.get_contents** — Move the blob-size cap into a bounded object-read contract before full blob materialization, retaining current error shape.
   - Payoff: Bounds resources for large ordinary repository files.
   - Check: Use fake object reader indicating an over-budget blob and verify full content is never requested.
3. **samverk/api_repositories.py RepositoriesAPI.get_contents** — Define pagination for very large tree answers, including cursor tied to commit and path.
   - Payoff: Keeps client tree browsing practical on repositories with large directories.
   - Check: Enumerate synthetic tree pages and compare union to the existing ordered listing.
4. **samverk/api_repositories.py RepositoriesAPI._entry_dict** — Expose a documented display category for executable and symbolic-link modes without changing the underlying Git type.
   - Payoff: Improves tree browsing and keeps raw mode authoritative.
   - Check: Check synthetic regular/executable/symlink/gitlink entries and unchanged mode fields.
5. **samverk/api_repositories.py RepositoriesAPI.get_contents** — Consolidate duplicate tree response construction so nested and root paths cannot drift in field defaults.
   - Payoff: Reduces maintenance burden across API revisions.
   - Check: Golden response-key contract for root tree and nested tree.

Coverage note: 5 qualifying public proposals; bounded sample, no code changes or tests executed.


## 2027-01-01

Default branch `main` at [`f23ae6dc84ad`](https://github.com/hrabanazviking/RuneForgeAI-Samverk/tree/f23ae6dc84ad931790cbda4783c315bb397ed7cb); public, active.

Proposal-only review by Sága | RuneForgeAI Research Skald. Scope: bounded pinned-source sample and cumulative idea-ledger comparison. No execution.

1. **samverk/repo_stats.py render_summary_page** — Show computation receipt: Render graph summary's computation time and cache status beside the aggregate counts.
   - Payoff: Readers can assess freshness without inferring it.
   - Check: Render two mock summaries with cache flag changes..
2. **samverk/repo_stats.py RepoStatsService.summary** — Bound contributor list view: Offer an optional pagination layer after aggregation, retaining exact full count separately.
   - Payoff: Large histories remain readable.
   - Check: Fixture with 100 author identities and repeated counts..
3. **samverk/repo_insights.py RepoInsights** — Model size observation separately: Attach independent size-observation time rather than imply graph summary timestamp applies to filesystem measurement.
   - Payoff: Honest mixed-time metrics.
   - Check: Fake summary cached yesterday and size measured today..
4. **samverk/saved_filters.py render_sidebar** — Render original target grouping count: Display count beside each target heading without exposing query values.
   - Payoff: Better navigation when filters grow.
   - Check: Render two issues and one PR fixture..
5. **samverk/saved_filters.py get_filter** — Apply shared normalized-name lookup: Use same name validation/normalization rules on retrieval and creation while retaining compatibility for existing saved names.
   - Payoff: Predictable retrieval of valid labels.
   - Check: Compare stored then fetched trimmed name using fixture..
6. **samverk/saved_filters.py delete_filter** — Expose deletion receipt: Distinguish removed entry from ordinary missing/repeated deletion in an optional response contract.
   - Payoff: Clear retry semantics.
   - Check: Remove synthetic personal filter and repeat..
7. **samverk/sync_status.py render_sync_status_page** — Semantic timestamp markup: Render recorded times using datetime attribute with unchanged plain-language labels.
   - Payoff: Enables accessible interpretation and machine-readable dates.
   - Check: Parse mock last attempt and absent success markup..
8. **samverk/sync_status.py status_to_dict** — Expose provenance for absent object count: Distinguish migrated old record with no count from new measured zero without changing count null semantics.
   - Payoff: Avoids confusing unavailable with zero.
   - Check: Synthetic legacy and new row fixtures..
9. **samverk/saved_filters.py SavedFilterStore** — Add revision precondition to edits: If adding an edit operation, preserve personal filter identity and require matching updated-at revision to avoid stale overwrites.
   - Payoff: Safe multi-tab edits.
   - Check: Two offline snapshots followed by first edit and stale second edit..

Coverage note: 9 qualifying public proposals; bounded sample, no code changes or tests executed.
