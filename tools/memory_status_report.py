#!/usr/bin/env python3
"""Read-only memory-status reporter for Samverk.

Adopter of the cross-repo Memory Status + Refusal Schema v1.0
(Strix Study slice F4d; schema: MimirAlloc repo
``docs/MEMORY_STATUS_SCHEMA_v1.md``, slice F1; pattern: HugrGate F2,
SnowFall F3, Verdandi F4a, Runmal F4b, Tviheimr F4c). Samverk is
Volmarr's sovereign version-control forge -- NOT a multi-agent
coordination system (the dispatch brief's description was stale;
the repo itself, its README and GOAL records say version-control
forge, and this reporter is built from the repo's own surfaces).

Process shape (samverk/run_model.py, S-345): ONE server process
serves everything HTTP -- web, API, git smart HTTP and the LFS API,
entered by ``python3 -m samverk serve`` (samverk/cli.py -> 
samverk.server.serve), default bind 127.0.0.1:8737
(samverk/config.py DEFAULT_HOST/DEFAULT_PORT; config-file / env /
CLI governed, so the port is a default, not a promise). Background
jobs are SEPARATE periodic worker processes (webhook-delivery,
weekly-digest, artifact-expiry, mirror-sync), each its own entry
point, never inside the server process; processes share one data
root / database and, by the run model's own law, no Samverk process
talks to another over a socket. Git over SSH arrives via the host
sshd as a forced command -- no family process listens for it.

Samverk governs no memory admission, keeps none of the seven
accounting counters of schema section 2.4 as counters, has no
byte-class table, no pressure rung, no memory op-rate budget, no
GPU circuit, and issues no memory refusals. Concepts this producer
cannot supply are ABSENT (omitted and named in
``declared_absences``), never zero-filled into a lie -- except the
honest empty refusal form below.

Refusals Samverk DOES issue are not memory refusals, and none is
re-labelled: storage quotas (samverk/repo_quotas.py, enforced at
receive time -- bytes of repository DISK storage, not memory),
HTTP request-rate limiting (samverk/rate_limit.py -- per-IP /
per-account token buckets with Retry-After; request rate, not the
schema's migration/registration/map_unmap op-rate), and permission
refusals. The schema refusal form therefore stays honestly empty:
``refusals: []`` with
``refusal_capability: "absent_no_memory_admission"``.

Health/status surfaces carry no memory counters: /healthz probes
the database and reports up/down + schema version
(samverk/health_status.py); the admin status page gathers disk,
database, index-lag and job-backlog numbers from the database at
request time. None of that is observable from /proc, and this
reporter never contacts the server over HTTP.

Backends: Samverk consumes no inference backend. Outbound TCP of
the workers is webhook delivery and git mirror sync to
operator-configured remotes -- egress, not named backends -- so
live established connections are emitted as unlabelled
``backend_observations`` (relationship: "consumer_observation");
no connection -> no observation. Config files, databases and
process environments are NOT read.

Read-only by construction: this module only reads files under
/proc and /sys and writes the single JSON document to stdout. It
opens nothing for writing, sends no signal, and imports only the
standard library.

Host-observable counters only:
- per-process RSS from /proc/<pid>/status, emitted as
  ``resident_estimate`` (schema state 4) and labelled an estimate;
- per-client DRM totals from /proc/<pid>/fdinfo where the driver
  itself attributes them (deduped by drm-client-id) -- Samverk is a
  CPU-only Python process, so this is normally empty;
- amdgpu VRAM/GTT sysfs totals as DEVICE-scope platform
  observations only, never attributed to any process;
- boot identity verbatim from /proc/sys/kernel/random/boot_id (a
  UUID string; the schema's uint64 ``boot_generation`` lease field
  is ABSENT for this producer -- a UUID is not fabricated into a
  uint64);
- host MemAvailable/MemTotal and memory PSI as platform
  observations, each with its source labelled.

Usage:
    python3 tools/memory_status_report.py [--pid PID] [--port 8737]
            [--proc-root /proc] [--sys-root /sys] [--pretty]

Without --pid, the root PID is discovered as the process listening
on --port (default 8737, the config default) by matching socket
inodes in /proc/net/tcp* against /proc/<pid>/fd; failing that, by
scanning /proc cmdlines for Samverk's entry points (server role
preferred over worker roles; a process whose parent is also a
candidate is not a root). Read-only, no ss/netstat dependency.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

SCHEMA_VERSION = "1.0"
PRODUCER = "samverk-memory-status-reporter"
MAX_PROCESSES = 32  # bounded: resident + descendants, hard cap (schema 2.8 spirit)

KNOWN_REFUSAL_CATEGORIES = (
    "stale_lease",
    "no_snapshot",
    "forecast_overflow",
    "exceeds_headroom",
    "byte_class_driver",
    "byte_class_system",
    "op_rate",
    "circuit_open",
    "retirement_refused",
    "generation_stale",
    "state_error",
)

DECLARED_ABSENCES = (
    "boot_generation_uint64: no lease-carrying surface; boot_id reported verbatim as a string instead",
    "controller_generation: no issuing controller/governor",
    "owner_scope_lease: no leases are issued; owner_scope names the observed tree only",
    "request_nonce: no lease requests",
    "freshness_window_ms: no admission freshness bound exists",
    "accounting_states_other_than_resident_estimate: Samverk keeps no seven-state counters (schema 2.4 subset declared: resident_estimate only, labelled an estimate)",
    "session_and_peer_state: Samverk sessions/accounts live in its database (data root), not in any /proc-observable surface; no session or peer state is emitted",
    "pressure_rung: no pressure policy (schema 2.5 ABSENT for this producer class)",
    "byte_class_table: no byte classes, backends, or device GUID charges (schema 2.6 ABSENT); no grand total is computed or exposed",
    "reclaim_and_trim_counters: no pagepool (schema 2.7 ABSENT)",
    "fence_counters: no fence interface (schema 2.7 ABSENT)",
    "retirement_counters: no retirement ledger (schema 2.7 ABSENT)",
    "op_rate_counters: no memory operation-rate budget (schema 2.7 ABSENT); samverk/rate_limit.py token buckets are HTTP request rate per IP/account, not the schema op-rate classes, and are not re-labelled as one",
    "gpu_circuit_state: no GPU admission circuit (schema 2.7 ABSENT)",
    "storage_quota_counters: per-repository/per-user quotas (samverk/repo_quotas.py, samverk/quotas.py) are bytes of repository disk storage measured in the data root/database; they are not memory counters, have no /proc surface, and are not emitted",
    "health_and_job_counters: /healthz and the admin status page (samverk/health_status.py) report database/schema/disk/index-lag/job-backlog from the database at request time; no memory counters, no /proc surface, and the reporter never contacts the server over HTTP",
    "backend_internals: Samverk consumes no inference backend; workers' outbound connections are webhook/mirror egress to operator-configured remotes, observed live only and never labelled as named backends",
    "refusal_object: Samverk issues no memory refusals; empty form emitted (refusals == []). Its real refusals are storage-layer (receive-time quota), request-rate (rate_limit token buckets) and permission refusals -- none is a memory-admission refusal",
)


# --------------------------------------------------------------------------
# Refusal-object helpers (schema section 3, consumer side)
# --------------------------------------------------------------------------

def classify_refusal(obj):
    """Return a schema-conforming view of a refusal object.

    Unknown categories map to ``state_error`` with the original ``reason``
    preserved verbatim (schema section 1). An unrecognised major schema
    version is a ``state_error``, never a silent downgrade. Known objects
    pass through unchanged; unknown *fields* are ignored by callers, not
    treated as errors.
    """
    if not isinstance(obj, dict):
        return {"schema_version": SCHEMA_VERSION, "category": "state_error",
                "reason": "refusal_not_an_object", "retry_category": "terminal"}
    version = str(obj.get("schema_version", ""))
    major = version.split(".", 1)[0]
    if major != "1":
        return {"schema_version": SCHEMA_VERSION, "category": "state_error",
                "reason": str(obj.get("reason", "")),
                "retry_category": "terminal",
                "rejected_schema_version": version}
    if obj.get("category") not in KNOWN_REFUSAL_CATEGORIES:
        mapped = dict(obj)
        mapped["category"] = "state_error"
        return mapped
    return obj


def accepts_schema_version(version):
    """Admission-side check: only major version 1 is implemented."""
    return str(version).split(".", 1)[0] == "1"


# --------------------------------------------------------------------------
# /proc and /sys readers (all read-only; missing data -> None, never guessed)
# --------------------------------------------------------------------------

def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def _parse_kb(text, key):
    if text is None:
        return None
    for line in text.splitlines():
        if line.startswith(key + ":"):
            parts = line.split()
            try:
                return int(parts[1]) * 1024
            except (IndexError, ValueError):
                return None
    return None


def read_process(proc_root, pid):
    """One process observation, or None if the process is gone."""
    base = os.path.join(proc_root, str(pid))
    status = _read_text(os.path.join(base, "status"))
    if status is None:
        return None
    stat = _read_text(os.path.join(base, "stat"))
    ppid = None
    comm = None
    if stat is not None:
        # comm is parenthesised and may contain spaces/parens: split on last ')'
        try:
            lparen = stat.index("(")
            rparen = stat.rindex(")")
            comm = stat[lparen + 1:rparen]
            ppid = int(stat[rparen + 2:].split()[1])
        except (ValueError, IndexError):
            pass
    name = None
    for line in status.splitlines():
        if line.startswith("Name:"):
            name = line.split(":", 1)[1].strip()
            break
    cmdline_raw = _read_text(os.path.join(base, "cmdline"))
    cmdline = None
    if cmdline_raw:
        cmdline = cmdline_raw.replace("\x00", " ").strip() or None
    obs = {
        "pid": pid,
        "ppid": ppid,
        "comm": comm or name,
        "cmdline": cmdline,
        "rss_bytes": _parse_kb(status, "VmRSS"),
        "rss_is_estimate": True,
        "rss_source": "/proc/<pid>/status VmRSS",
        "drm_clients": read_fdinfo_clients(base),
    }
    return obs


def read_fdinfo_clients(proc_pid_dir):
    """Per-client DRM totals the driver itself attributes to this process.

    fdinfo entries are deduped by drm-client-id (several fds can name the
    same client; summing them would double-count). Values keep the
    driver's own key names, converted KiB -> bytes where the unit is KiB.
    Returns a bounded list (at most 8 clients).
    """
    fdinfo_dir = os.path.join(proc_pid_dir, "fdinfo")
    try:
        names = sorted(os.listdir(fdinfo_dir))
    except OSError:
        return []
    clients = {}
    for name in names:
        text = _read_text(os.path.join(fdinfo_dir, name))
        if not text or "drm-client-id" not in text:
            continue
        fields = {}
        for line in text.splitlines():
            if ":" not in line:
                continue
            key, _, rest = line.partition(":")
            fields[key.strip()] = rest.strip()
        client_id = fields.get("drm-client-id")
        if client_id is None or client_id in clients:
            continue
        entry = {"client_id": client_id, "source": "/proc/<pid>/fdinfo"}
        if "drm-driver" in fields:
            entry["driver"] = fields["drm-driver"]
        if "drm-pdev" in fields:
            entry["pdev"] = fields["drm-pdev"]
        for key, value in fields.items():
            if key.startswith("drm-") and key not in (
                    "drm-driver", "drm-pdev", "drm-client-id"):
                parts = value.split()
                try:
                    number = int(parts[0])
                except (IndexError, ValueError):
                    continue
                if len(parts) > 1 and parts[1] == "KiB":
                    entry[key + "_bytes"] = number * 1024
                else:
                    entry[key] = number
            elif "-alloc" in key:  # e.g. amdxdna heap counters, "3082 MiB"
                parts = value.split()
                try:
                    number = int(parts[0])
                except (IndexError, ValueError):
                    continue
                if len(parts) > 1 and parts[1] == "KiB":
                    entry[key + "_bytes"] = number * 1024
                elif len(parts) > 1 and parts[1] == "MiB":
                    entry[key + "_bytes"] = number * 1024 * 1024
        clients[client_id] = entry
        if len(clients) >= 8:
            break
    return list(clients.values())


def discover_children(proc_root, pid):
    """Direct children via /proc/<pid>/task/*/children (read-only)."""
    children = set()
    task_dir = os.path.join(proc_root, str(pid), "task")
    try:
        tids = os.listdir(task_dir)
    except OSError:
        tids = []
    for tid in tids:
        text = _read_text(os.path.join(task_dir, tid, "children"))
        if text:
            for token in text.split():
                try:
                    children.add(int(token))
                except ValueError:
                    pass
    return sorted(children)


def collect_tree(proc_root, root_pid):
    """Resident + descendants, breadth-first, hard-capped at MAX_PROCESSES."""
    order = []
    seen = set()
    queue = [root_pid]
    while queue and len(order) < MAX_PROCESSES:
        pid = queue.pop(0)
        if pid in seen:
            continue
        seen.add(pid)
        obs = read_process(proc_root, pid)
        if obs is None:
            continue
        order.append(obs)
        queue.extend(discover_children(proc_root, pid))
    return order


def discover_pid_by_port(proc_root, port):
    """PID listening on a TCP port, from /proc/net/tcp* + fd inode match."""
    port_hex = format(port, "04X")
    inodes = set()
    for name in ("tcp", "tcp6"):
        text = _read_text(os.path.join(proc_root, "net", name))
        if not text:
            continue
        for line in text.splitlines()[1:]:
            parts = line.split()
            if len(parts) > 9 and parts[3] == "0A":  # LISTEN
                if parts[1].rsplit(":", 1)[-1].upper() == port_hex:
                    inodes.add(parts[9])
    if not inodes:
        return None
    try:
        pids = [int(n) for n in os.listdir(proc_root) if n.isdigit()]
    except OSError:
        return None
    for pid in sorted(pids):
        fd_dir = os.path.join(proc_root, str(pid), "fd")
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            try:
                target = os.readlink(os.path.join(fd_dir, fd))
            except OSError:
                continue
            if target.startswith("socket:[") and target[8:-1] in inodes:
                return pid
    return None


# Samverk names no backend peers: outbound remotes are
# operator-configured (webhooks, git mirrors), so no port is
# labelled. Bytes are never inferred from a connection.
KNOWN_BACKEND_PORTS = {}  # Samverk names no inference backends; live
# outbound connections are reported unlabelled (webhook deliveries and
# git mirror sync go to operator-configured remotes, not named backends).


def _parse_remote(hex_addr):
    """Decode a /proc/net/tcp remote_address 'HHHHHHHH:PPPP' (v4)."""
    try:
        ip_hex, port_hex = hex_addr.rsplit(":", 1)
        port = int(port_hex, 16)
        if len(ip_hex) == 8:
            octets = [int(ip_hex[i:i + 2], 16) for i in (6, 4, 2, 0)]
            return ".".join(str(o) for o in octets), port
        return ip_hex, port
    except ValueError:
        return None, None


# Entry-point tokens for cmdline discovery, from samverk/run_model.py
# (S-345) and samverk/cli.py: the server role is preferred (score 0);
# each periodic worker role scores 1. The mirror-sync role has no
# standalone __main__ (a scheduler tick calls its service entry), so
# its service name is a token too.
ENTRY_TOKENS = (
    (0, "samverk serve"),
    (0, "-m samverk serve"),
    (0, "samverk.server"),
    (1, "samverk.webhook_delivery"),
    (1, "samverk.digest_job"),
    (1, "samverk.artifact_expiry"),
    (1, "samverk.sync_scheduler"),
)


def discover_pid_by_cmdline(proc_root):
    """Root Samverk PID from /proc cmdlines (read-only scan).

    A candidate whose parent is also a candidate is not a root.
    Server-role candidates win over worker-role candidates; ties
    break on the lowest PID, so the result is deterministic.
    """
    try:
        pids = [int(n) for n in os.listdir(proc_root) if n.isdigit()]
    except OSError:
        return None
    candidates = {}
    for pid in sorted(pids):
        obs = read_process(proc_root, pid)
        if obs is None or not obs["cmdline"]:
            continue
        cmdline = obs["cmdline"]
        if "memory_status_report" in cmdline:
            continue  # never discover the reporter itself
        for score, token in ENTRY_TOKENS:
            if token in cmdline:
                candidates[pid] = (score, obs["ppid"])
                break
    roots = [(score, pid) for pid, (score, ppid) in candidates.items()
             if ppid not in candidates]
    if not roots:
        return None
    roots.sort()
    return roots[0][1]


def read_backend_observations(proc_root, processes):
    """Established outbound TCP connections of the observed tree.

    Consumer observation only (F3 pattern): a connection the driver of
    this report can see in /proc/net/tcp* whose socket inode belongs to
    an observed process. Listening sockets and other processes'
    connections are excluded. Returns a bounded list (at most 8).
    """
    inodes = {}
    for obs in processes:
        fd_dir = os.path.join(proc_root, str(obs["pid"]), "fd")
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            try:
                target = os.readlink(os.path.join(fd_dir, fd))
            except OSError:
                continue
            if target.startswith("socket:[") and target.endswith("]"):
                inodes[target[8:-1]] = obs["pid"]
    if not inodes:
        return []
    observations = []
    for name in ("tcp", "tcp6"):
        text = _read_text(os.path.join(proc_root, "net", name))
        if not text:
            continue
        for line in text.splitlines()[1:]:
            parts = line.split()
            if len(parts) > 9 and parts[3] == "01":  # ESTABLISHED
                pid = inodes.get(parts[9])
                if pid is None:
                    continue
                ip, port = _parse_remote(parts[2])
                entry = {
                    "pid": pid,
                    "relationship": "consumer_observation",
                    "remote_port": port,
                    "source": "/proc/net/%s + /proc/<pid>/fd" % name,
                }
                if ip is not None:
                    entry["remote_address"] = ip
                if port in KNOWN_BACKEND_PORTS:
                    entry["peer_label"] = KNOWN_BACKEND_PORTS[port]
                observations.append(entry)
                if len(observations) >= 8:
                    return observations
    return observations


def read_meminfo(proc_root):
    text = _read_text(os.path.join(proc_root, "meminfo"))
    if text is None:
        return {}
    out = {}
    for key in ("MemTotal", "MemAvailable"):
        value = _parse_kb(text, key)
        if value is not None:
            out[key] = value
    return out


def read_psi_memory(proc_root):
    text = _read_text(os.path.join(proc_root, "pressure", "memory"))
    if text is None:
        return {}
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        kind = parts[0]
        for token in parts[1:]:
            if "=" in token:
                key, _, value = token.partition("=")
                try:
                    out["psi_memory_%s_%s" % (kind, key)] = (
                        int(value) if key == "total" else float(value))
                except ValueError:
                    pass
    return out


def read_monotonic_ms(proc_root):
    text = _read_text(os.path.join(proc_root, "uptime"))
    if text:
        try:
            return int(float(text.split()[0]) * 1000)
        except (ValueError, IndexError):
            pass
    return None


def read_amdgpu_device_totals(sys_root):
    """Device-scope amdgpu totals. Never attributed to a process."""
    drm_dir = os.path.join(sys_root, "class", "drm")
    try:
        cards = sorted(n for n in os.listdir(drm_dir)
                       if n.startswith("card") and n[4:].isdigit())
    except OSError:
        return []
    devices = []
    for card in cards:
        dev_dir = os.path.join(drm_dir, card, "device")
        entry = {"card": card, "scope": "device_total_not_process_attributed",
                 "source": "/sys/class/drm/<card>/device/mem_info_*"}
        found = False
        for key in ("mem_info_vram_total", "mem_info_vram_used",
                    "mem_info_gtt_total", "mem_info_gtt_used",
                    "mem_info_vis_vram_total", "mem_info_vis_vram_used"):
            text = _read_text(os.path.join(dev_dir, key))
            if text is not None:
                try:
                    entry[key + "_bytes"] = int(text.strip())
                    found = True
                except ValueError:
                    pass
        if found:
            devices.append(entry)
    return devices


# --------------------------------------------------------------------------
# Status builder
# --------------------------------------------------------------------------

def build_status(pid, proc_root="/proc", sys_root="/sys"):
    tree = collect_tree(proc_root, pid)
    if not tree:
        raise LookupError("no such process: %d" % pid)
    resident = tree[0]
    children = tree[1:]
    tree_rss = sum(o["rss_bytes"] or 0 for o in tree)

    meminfo = read_meminfo(proc_root)
    psi = read_psi_memory(proc_root)
    monotonic_ms = read_monotonic_ms(proc_root)
    boot_id = _read_text(os.path.join(
        proc_root, "sys", "kernel", "random", "boot_id"))
    devices = read_amdgpu_device_totals(sys_root)

    processes = []
    for index, obs in enumerate(tree):
        entry = {
            "pid": obs["pid"],
            "ppid": obs["ppid"],
            "role": "resident" if index == 0 else "child",
            "comm": obs["comm"],
            "cmdline": obs["cmdline"],
            "resident_estimate_bytes": obs["rss_bytes"],
            "resident_estimate_is_estimate": True,
            "resident_estimate_source": obs["rss_source"],
        }
        if obs["drm_clients"]:
            entry["drm_clients"] = obs["drm_clients"]
        processes.append(entry)

    backends = read_backend_observations(proc_root, tree)

    doc = {
        "schema_version": SCHEMA_VERSION,
        "producer": PRODUCER,
        # The reporter's source sequence is the host monotonic sample
        # instant: monotonically increasing across samples on one boot,
        # never a wall-clock age claim (schema 2.3).
        "source_sequence": monotonic_ms,
        "sampled_at_monotonic_ms": monotonic_ms,
        "snapshot_flags": ["approximate"],
        "owner_scope": "samverk-process-tree",
        "boot_id": boot_id.strip() if boot_id else None,
        "boot_id_source": "/proc/sys/kernel/random/boot_id",
        "resident_pid": resident["pid"],
        "resident_estimate_bytes": resident["rss_bytes"],
        "resident_estimate_is_estimate": True,
        "tree_process_count": len(tree),
        "tree_resident_estimate_bytes": tree_rss,
        "tree_resident_estimate_is_estimate": True,
        "child_count": len(children),
        "processes": processes,
        "backend_observations": backends,
        "platform_observations": {
            "host_mem_total_bytes": meminfo.get("MemTotal"),
            "host_mem_available_bytes": meminfo.get("MemAvailable"),
            "host_mem_source": "/proc/meminfo",
            **psi,
            "psi_source": "/proc/pressure/memory",
        },
        "gpu_device_observations": devices,
        "refusals": [],
        "refusal_capability": "absent_no_memory_admission",
        "declared_absences": list(DECLARED_ABSENCES),
    }
    if children:
        first = children[0]
        doc["child_pid"] = first["pid"]
        doc["child_resident_estimate_bytes"] = first["rss_bytes"]
        doc["child_resident_estimate_is_estimate"] = True
    # field_count: top-level scalar fields (schema 2.1) in this document.
    doc["field_count"] = sum(
        1 for value in doc.values()
        if isinstance(value, (str, int, float, bool)) or value is None) + 1
    return doc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pid", type=int, default=None,
                        help="Samverk PID (default: discover via --port, then cmdline scan)")
    parser.add_argument("--port", type=int, default=8737,
                        help="port the Samverk server listens on (default 8737)")
    parser.add_argument("--proc-root", default="/proc")
    parser.add_argument("--sys-root", default="/sys")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)

    pid = args.pid
    if pid is None:
        pid = discover_pid_by_port(args.proc_root, args.port)
    if pid is None:
        pid = discover_pid_by_cmdline(args.proc_root)
    if pid is None:
        print("no Samverk process found (port %d or entry-point "
              "cmdline scan)" % args.port, file=sys.stderr)
        return 2
    try:
        doc = build_status(pid, args.proc_root, args.sys_root)
    except LookupError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    json.dump(doc, sys.stdout, indent=2 if args.pretty else None,
              sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
