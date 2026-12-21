# Memory Status Conformance — Samverk (Schema v1.0)

Producer: `tools/memory_status_report.py` (`samverk-memory-status-reporter`),
Strix Study slice F4d. Schema: `docs/MEMORY_STATUS_SCHEMA_v1.md` in the
MimirAlloc repo (slice F1). Pattern: HugrGate F2, SnowFall F3, Verdandi
F4a, Rúnmál F4b, Tvíheimr F4c. This repo had no `tools/` directory; it is
created fresh here, mirroring the F2 filename — the repo's own conventions
are the `samverk/` package, root `tests/` (pytest) and root `docs/`.

## What Samverk is (from the repo, not the brief)

Samverk is a sovereign, open-source **version-control forge** (AGPL,
clean-room GitHub-class forge) — not a multi-agent coordination system.
Process shape (`samverk/run_model.py`, S-345): **one server process**
serves everything HTTP (web, API, git smart HTTP, LFS API), entered by
`python3 -m samverk serve` (`samverk/cli.py` → `samverk.server.serve`),
default bind `127.0.0.1:8737` (`samverk/config.py` `DEFAULT_HOST` /
`DEFAULT_PORT`; config-file / env / CLI governed, so 8737 is a default,
not a promise). Background jobs are **separate periodic worker
processes** — webhook-delivery (`samverk.webhook_delivery`), weekly
digest (`samverk.digest_job`), artifact-expiry
(`samverk.artifact_expiry`), mirror-sync (a scheduler tick calling
`samverk.sync_scheduler`) — never inside the server process. Processes
share one data root / database; by the run model's own law no Samverk
process talks to another over a socket. Git over SSH arrives via the
host sshd as a forced command — no family process listens for it.

## What is observed

The reporter discovers one Samverk process tree: by `--pid`, else as
the listener on `--port` (default 8737) via socket-inode match over
/proc, else by scanning /proc cmdlines for the run model's entry
points (server role preferred over worker roles; a process whose
parent is also a candidate is not a root). It emits ONE schema-v1.0
status JSON covering that tree (hard-capped at 32 processes).

- Per-process RSS from `/proc/<pid>/status` VmRSS, emitted as
  `resident_estimate_bytes` with `*_is_estimate: true` everywhere.
- Per-client DRM totals from `/proc/<pid>/fdinfo`, deduped by
  drm-client-id — normally empty: Samverk is a CPU-only Python process.
- amdgpu VRAM/GTT sysfs totals as **device-scope** observations
  (`scope: device_total_not_process_attributed`), never a process's bytes.
- `boot_id` verbatim from `/proc/sys/kernel/random/boot_id` (string; the
  schema's uint64 `boot_generation` lease field is declared ABSENT).
- Host MemAvailable/MemTotal + memory PSI as platform observations with
  source labels (`/proc/meminfo`, `/proc/pressure/memory`).
- `backend_observations`: established outbound TCP connections of the
  observed tree only, **unlabelled** — Samverk consumes no inference
  backend, and worker egress (webhook deliveries, git mirror sync) goes
  to operator-configured remotes, not named backends. No connection →
  no observation. Config files, databases and process environments are
  NOT read.
- `source_sequence` = host monotonic sample instant (ms), with
  `sampled_at_monotonic_ms` and `snapshot_flags: ["approximate"]`.

## Bounds (§2.8)

Top-level scalar `field_count` is 19 in the fixture document (≤ 64
bound). Process list is the observed tree, hard-capped at 32. Backend
observations capped at 8, DRM clients at 8 per process. No per-tenant,
per-region, or per-allocation lists exist in the emitted object.

## Declared absences (§4)

18 entries in `declared_absences`, including: lease identity (boot
generation uint64, controller generation, owner-scope lease, request
nonce), freshness window, the other six accounting states,
**session_and_peer_state** (sessions/accounts live in Samverk's
database, not in any /proc-observable surface), pressure rung,
byte-class table, reclaim/trim, fence, retirement, op-rate,
GPU circuit, **storage_quota_counters**, **health_and_job_counters**,
backend internals, and the refusal object.

Refusals: Samverk issues no memory refusals → honest empty form
`refusals: []` + `refusal_capability: "absent_no_memory_admission"`.
Its real refusals are **not memory refusals** and are not re-labelled:
storage quotas (`samverk/repo_quotas.py`, enforced at receive time —
bytes of repository *disk* storage), HTTP request-rate limiting
(`samverk/rate_limit.py` — per-IP / per-account token buckets with
Retry-After; request rate, not the schema's memory op-rate classes),
and permission refusals.

Health/status: `/healthz` probes the database and reports up/down +
schema version; the admin status page (`samverk/health_status.py`)
gathers disk, database, index-lag and job-backlog numbers from the
database at request time. No memory counters; nothing there is
observable from /proc, and the reporter never contacts the server
over HTTP.

## F1 checklist (18 items)

PASS 7 (items 1, 2, 3, 4, 7, 18, plus the no-grand-total leg of 11;
item 6 counted with its PASS leg), N/A-with-declared-reason 11,
FAIL 0 — the same profile as F2/F3/F4a/F4b/F4c. Item-by-item scoring
is in the slice record (`SLICE_F4D_RECORD.md`, campaign folder).

## Live run

**NOT RUN — NO LIVE PROCESS.** No Samverk process was running on the
Muse VM at slice time (checked by port-8737 listener scan and by
/proc cmdline scan; the reporter exits 2 with "no Samverk process
found"), and no Samverk process or service was started, per the slice
gate. The live leg is owed at Samverk's next real run. Fixture
evidence stands in its place: `tests/test_memory_status_report.py` —
14 passed on the VM (synthetic /proc + /sys trees; runs anywhere).
