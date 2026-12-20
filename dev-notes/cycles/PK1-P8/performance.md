# PK1-P8 — performance measurement (WP8-03)

Work package WP8-03 of `plan.md`, as amended by finding F10 of
`plan-review.md` (`plan-amendments.md` governs). Measured on the
development host on 2026-11-12. The development host is not the
reference host of `performance.method`. Nothing below says that
PK-PERF-001 to PK-PERF-004 are satisfied; every verdict reads "on this
host".

Specification: `spec/mcp-context-serving/v1/requirements.md`
(PK-PERF-001 to PK-PERF-004) and `interfaces.yaml` (`performance`).
All four requirements are in `mcp-context-serving@v1`; the work order
named `access-control@v1` for PK-PERF-003, which holds no performance
requirement.

## 1. Result

Median over the repetitions, with minimum and maximum in brackets. All
times are milliseconds.

| Objective | Statistic of the method | Result on this host | Target | On this host |
|---|---|---|---|---|
| PK-PERF-001 start to briefing, two locked upstreams | median of 10 starts after 1 discarded; 5 repetitions | 304.7 (302.4–312.8) | under 2000 | met |
| PK-PERF-002 cached `get_context`, two upstreams, stdio | p95 of 200 identical calls after 1 warm-up; 5 repetitions | 5.9 (5.8–6.4) | at most 50 | met in the steady state; not met for two seconds after a change of the working copy (about 195, section 5.7) |
| PK-PERF-002 uncached `get_context`, two upstreams, stdio | p95 of 200 calls with distinct tasks; 5 repetitions | 9.3 (8.7–10.5) | at most 500 | met |
| PK-PERF-003 cached, 50 principals, closed loop without think time, 60 s | p95 of the class; 3 repetitions | 469.1 (466.4–470.7) | at most 50 | not met |
| PK-PERF-003 uncached, same run | p95 of the class; 3 repetitions | 475.7 (472.6–480.3) | at most 500 | met at p95; the maximum was 559 to 831 |
| PK-PERF-003, other reading of the method: 50 principals, one call per principal per second on a fixed schedule (50 calls per second), 30 s | p95 per class; 3 repetitions | cached 23.8 (23.0–24.0); uncached 30.2 (29.1–35.2) | 50 and 500 | met |
| PK-PERF-004 measurement on the reference host, in the release evidence | — | not measurable here | — | open: no reference host (A8-03); the tools and this record exist |

Without upstreams (the corpus in one repository) the numbers are the
same within the spread: start 301.9 (300.4–305.9), cached p95 5.8
(5.7–6.5), uncached p95 9.9 (8.8–11.0), 50 principals cached p95 478.6
(472.3–481.8) and uncached p95 479.4 (473.5–480.5). Two locked
upstreams cost nothing measurable in serving. This closes the PK1-P4
evidence gap FU-05.

The one missed objective is the cached latency under 50 principals in
a closed loop. Its cause is not one defect. The server computes for
about 6 ms (cached) or 9 ms (uncached) per call in one interpreter, so
it serves about 125 calls per second whatever the number of
principals; 50 principals that never pause then wait 50 / 125 = 0.4 s
each. Whether the method means that load is an open owner decision
(OD-71, plan review M-02). No product defect against a numbered
requirement was found; section 6 classifies every cause.

## 2. Host

| Fact | Value |
|---|---|
| Host | development container, Linux arm64 (kernel `7.2.12-orbstack-00394-gbecdd6130068`, a virtual machine; `lscpu` reports vendor Apple, no model name) |
| CPUs | 8 |
| Memory | 10 004 MiB |
| Operating system | Debian GNU/Linux 13 (trixie, 13.7), glibc 2.41 |
| Python | CPython 3.12.11 (Clang 20.1.4), the environment of `uv sync` |
| OpenSSL | 3.0.16 (11 Feb 2025), as linked by that Python |
| Git | 2.47.3 |
| Filesystem of the corpus and the logs | overlayfs (the container layer; the scratchpad) |
| Locked dependencies | `cryptography` 50.0.2, `h11` 0.16.0, `pyjwt` 2.15.1, `jsonschema` 4.26.0, `pyyaml` 6.0.3 |
| Program under test | the source tree of `feat/pk1-p8-beta`, `python -m processkit` with `PYTHONPATH=src`; `src/` at `7bd0e563` (unchanged by this work package) |
| Tools | `tools/perf` at `a098a2d0`; the runs of sections 5.4 (`logging-file`) and 5.8 and the second and third runs of 5.3 and of 64 and 65 access sets with the changes of `70901cc1` (same measurement code) |
| Other load | one measurement at a time, no test suite, no other agent. The processes of the agent session ran (a few per cent of one CPU), and a `grep` on the batch log every 10 s. The load average before a run was 0.5 to 2.7; it is the previous run |
| Reference host of the method | GitHub-hosted runner `ubuntu-24.04`, x86_64, 4 vCPU, 16 GiB, CPython 3.12 (A8-03): not this host |

One property of this host changes the reading of every number
(section 5.9): work that runs back to back is fast; the same work
after a pause of 50 ms or more takes three to four times the CPU time.
The literal method measures back to back, so it shows the fast case.

Not measured: the installed wheel. `--cmd` of the tools names the
program under test for the host phase; the environments of the
artifact run in the scratchpad were built from older sources.

## 3. Method

### 3.1 Parameters and their source

"Method" is `performance.method` in
`spec/mcp-context-serving/v1/interfaces.yaml`. "Choice" marks a point
on which the method is silent; the choice is this work package's and
is open to the owner.

| Parameter | Value | Source |
|---|---|---|
| Corpus | 200 Standards, 100 Skills, 100 ProcessSpecifications, 50 MCPServer entries, 25 DecisionRecords, 25 Documents: 500 items; synthetic, from a seeded generator | Method, `corpus`; `reference_repository` |
| Seed | 1 | Choice |
| Split | "split over the repository and two locked, fetched upstreams": of every kind, index modulo 4 of 0 or 1 stays in the repository, 2 goes to upstream `company`, 3 to upstream `platform`: 252, 124, and 124 items. Both are direct upstreams. Local Git repositories; `processkit fetch` and `processkit lock --yes` with the real CLI | Method for the fact; choice for the shares and the shape |
| Corpus digest, two upstreams | `sha256:ffb6f1e68046b6b383993ac7d8796dbc0bace3c3c43f462f6092f8db55933206` (the digest is taken with a placeholder for the upstream paths) | Method, `evidence` |
| Lock | `company` at `d751117776d9f4c658054b42741615de34105e26`, `sha256:7a6c7163…a526e`; `platform` at `6a264bd52be739f3e9f5c2c3b3e479419c07fea9`, `sha256:32e7ea07…d1b5` | Tool output |
| Corpus digest, one repository | `sha256:5d1427dca561e77530273ee454674860131af6f7fedc7c6bd22cf8b7a420ee4d`, the digest of the PK1-P3 record | Method, `evidence` |
| Start-up | process start to the `initialize` result with instructions; one discarded run, then the median of 10 runs | Method, `startup` |
| Cached | p95 of 200 identical `get_context` calls after one warm-up call | Method, `cached` |
| Uncached | p95 of 200 `get_context` calls with distinct `task` values | Method, `uncached` |
| Concurrency | 50 principals on loopback, each calling `get_context` in a loop for 60 s, alternating cached and uncached; p95 per class | Method, `concurrency` |
| Recorded | host, operating system, Python, filesystem, seed, corpus digest, sample counts, p50, p95, maximum | Method, `evidence` |
| Percentile | nearest rank (the 190th of 200 sorted samples) | Choice |
| Arguments | `{"task": "release ticket"}`; uncached adds a suffix no call used before; level 0 by default; 8 items in the result, 7 880 bytes of text (stdio, two upstreams) | Choice |
| Time between corpus and measurement | 3 s. The server reads the repository again on every request while a watched file is younger than two seconds (section 5.7) | Choice |
| Standard error of the stdio server | the null device | Choice |
| Repetitions | 5 for stdio, 3 for every shared-server run; each repetition with new server processes on the same corpus | Work order (at least three) |
| Load model of `concurrency` | literal run: a closed loop without think time (a principal sends when its last answer is complete). Second reading: a fixed schedule, one call per principal every S seconds with a random phase; latency counts from the scheduled time | Choice; OD-71 |
| Classes on the shared server | per principal, alternating: the fixed task (cached) and a new task (uncached). Before the measured time every identity makes one call with the fixed task; these first calls are reported apart | Method for alternating; choice for the warm-up |
| Principals | one TLS connection (kept alive) and one OIDC bearer token each, from a local issuer of `tests/fakes`; TLS with the test CA | Choice |
| Access sets | one per principal, all different: a Role and a Binding per user grant `get` and `list` on every ProcessSpecification, Skill, MCPServer, and DecisionRecord and on 150 of the 200 Standards, a different window for each; Documents are not granted. Each principal may read 425 of the 500 items | Work order ("real distinct access sets"); choice for the rules |
| Request limits | raised in the operator file to 60 000 calls per minute for a principal and 600 000 for the server. The defaults are 600 and 6 000 (section 5.8) | Choice |
| Log sink | a pipe on standard error that the tool drains; compared with a file and the null device in section 5.4 | Choice |
| Load generator | 4 client processes, one thread per principal | Choice |

### 3.2 Tools

```sh
uv run python tools/perf/corpus.py --seed 1 --upstreams 2 --check
uv run python tools/perf/mcp_smoke.py --upstreams 2 --repeat 5
uv run python tools/perf/server_smoke.py --principals 50 --seconds 60 \
  --repeat 3
uv run python tools/perf/server_smoke.py --principals 50 --interval 1 \
  --seconds 30 --repeat 3
```

- `corpus.py` builds the corpus; `--check` builds it twice and fails
  unless digest, upstream commits, and lock entries are equal,
  `validate` passes, and `get` serves the 500 items with the expected
  provenance (repository 252, `company` 124, `platform` 124).
- `mcp_smoke.py` measures over stdio with the real server process.
- `server_smoke.py` starts `processkit mcp serve --http` and loads it.
  It also records the calls per second, the server's CPU time and
  resident memory (`/proc`), and the decision records and log bytes.
- `stages.py` wraps about twenty functions of the request path and
  adds up wall and thread CPU time per stage (`--stages FILE` of both
  measurement tools). Section 5.3 says what it costs.
- `--cmd PROGRAM` names the program under test (an installed wheel).
- Unit tests: `tests/unit/perf` (21 tests).

### 3.3 Raw outputs

All in the scratchpad, not in the repository:

```text
/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/perf/raw/
```

| File | Content |
|---|---|
| `batch.log` | every run with its command line, start, end, exit code, and the load average |
| `stdio-up2.json`, `stdio-up0.json` | PK-PERF-001 and -002, with and without upstreams |
| `http-literal-up2.json`, `http-literal-up0.json` | PK-PERF-003, literal method |
| `http-closed-p{1,5,10,25,50}.json` | closed loop, 30 s |
| `http-schedule-p50-i{5,2,1,0.5,0.4}.json`, `http-schedule-p1-i{1,0.2,0.05}.json` | fixed schedule |
| `http-stages-*.json`, `*.stages.json`, `stdio-up2-stages*.json` | stage timers (three runs each) |
| `http-sink-{pipe,file,logging-file,null}.json` | log sinks; `invalid-first-attempt.http-sink-logging-file.json` is a run in which the tool had not selected the file sink |
| `http-sets{1,50,100}.json`, `http-sets{64,65}[-2,-3].json` | access sets and the view cache, with memory per second |
| `http-default-limits.json` | the literal run with the default request limits |
| `decision-records-per-call.txt` | log records of single calls |
| `racy-window.txt`, `http-change-during-load.txt` | calls after a change of the working copy |
| `stdio-spaced-calls.txt`, `host-idle-effect.txt` | the host effect of section 5.9 |
| `migrate-v0-dryrun-{1,2,3}.json` | section 7 |

Scratch scripts for the last four rows are beside `raw/`
(`series.py`, `touch.py`, `spaced.py`, `hostidle.py`, `logpeek.py`).

## 4. Results by the literal method

### 4.1 stdio (PK-PERF-001, PK-PERF-002)

Five repetitions; each row gives the median and the range of the
statistic over the repetitions.

| Corpus | Metric | Samples | p50 | p95 | Maximum |
|---|---|---|---|---|---|
| two upstreams | start to briefing | 10 × 5 | 304.7 (302.4–312.8) | 326.2 (310.9–343.3) | 326.2 (310.9–343.3) |
| two upstreams | cached `get_context` | 200 × 5 | 5.4 (5.4–5.5) | 5.9 (5.8–6.4) | 9.8 (9.6–11.8) |
| two upstreams | uncached `get_context` | 200 × 5 | 8.5 (8.4–8.8) | 9.3 (8.7–10.5) | 14.8 (13.0–25.5) |
| one repository | start to briefing | 10 × 5 | 301.9 (300.4–305.9) | 325.3 (305.1–337.1) | 325.3 (305.1–337.1) |
| one repository | cached `get_context` | 200 × 5 | 5.5 (5.4–5.5) | 5.8 (5.7–6.5) | 10.1 (9.6–11.7) |
| one repository | uncached `get_context` | 200 × 5 | 8.6 (8.4–8.7) | 9.9 (8.8–11.0) | 16.6 (13.0–24.7) |

The statistic of the method for the start is the median (p50 column).
The briefing is 1 072 bytes (the summarized form). The discarded first
start took 298 to 310 ms with upstreams.

### 4.2 Shared server (PK-PERF-003)

50 principals, 50 different access sets, closed loop, 60 s, three
repetitions. No call failed.

| Corpus | Calls per second | Class | Samples per run | p50 | p95 | Maximum |
|---|---|---|---|---|---|---|
| two upstreams | 125.3 (124.9–125.9) | cached | 3 752–3 797 | 396.8 (396.0–399.4) | 469.1 (466.4–470.7) | 835.4 (822.1–900.4) |
| two upstreams | | uncached | 3 743–3 756 | 401.6 (400.0–403.7) | 475.7 (472.6–480.3) | 590.2 (558.8–830.7) |
| one repository | 124.7 (123.7–124.8) | cached | | 400.1 (400.0–404.3) | 478.6 (472.3–481.8) | 762.2 (753.7–953.9) |
| one repository | | uncached | | 405.6 (403.8–406.1) | 479.4 (473.5–480.5) | 687.6 (640.0–842.8) |

During the runs the server used 1.00 CPU of 8 (CPU time per wall
second) and 8.0 ms of CPU time per call. It wrote 500 decision records
and 215 225 bytes of log per call. Resident memory was 121 to 128 MiB.
The first call of each of the 50 principals, all at once, took 3.0 s
at the median and 5.9 s at most: each builds the view of its access
set (section 5.6).

## 5. Investigation (plan review, finding 10)

### 5.1 One principal over HTTP next to stdio

The same call, one caller, back to back, two upstreams:

| Path | Cached p50 | Cached p95 | Uncached p50 | Uncached p95 |
|---|---|---|---|---|
| stdio, `local` principal (5 × 200) | 5.4 | 5.9 | 8.5 | 9.3 |
| HTTPS, one principal with a token (3 × 30 s) | 6.1 (6.0–6.1) | 7.3 (7.3–7.4) | 8.6 (8.6–8.7) | 10.1 (10.0–10.2) |

The shared server adds 0.7 ms to a cached call and 0.1 ms to an
uncached one. The two paths spend their time differently (section
5.3): stdio builds the access set of the `local` principal on every
request (3.2 ms); the shared server does not, and writes decision
records instead (3.4 ms). TLS and the token together cost 0.3 ms.

### 5.2 Throughput and latency by the number of principals

Closed loop without think time, 30 s, three repetitions, one access
set per principal:

| Principals | Calls per second | Cached p50 | Cached p95 | Uncached p50 | Uncached p95 | Server CPU per call |
|---|---|---|---|---|---|---|
| 1 | 131.6 (130.8–131.6) | 6.1 | 7.3 (7.3–7.4) | 8.6 | 10.1 (10.0–10.2) | 7.5 |
| 5 | 130.5 (130.2–130.9) | 36.0 | 46.1 (46.1–46.4) | 38.7 | 49.5 (49.0–49.9) | 7.7 |
| 10 | 129.0 (128.1–129.4) | 75.4 | 92.0 (91.1–92.6) | 77.8 | 95.5 (95.5–97.0) | 7.8 |
| 25 | 128.0 (127.3–128.5) | 193.4 | 228.5 (226.6–229.1) | 197.3 | 233.9 (231.8–237.6) | 7.9 |
| 50 | 125.8 (125.2–127.5) | 393.1 | 467.0 (458.2–486.5) | 400.3 | 477.9 (470.1–482.4) | 8.0 |

The throughput does not depend on the number of principals. The
latency is the number of principals times the service time (Little's
law for a closed loop: 50 / 125.8 = 0.40 s). The server is busy with
one CPU at every row. Up to 5 principals the cached objective holds in
a closed loop on this host; from 10 on it does not. A closed loop of
50 principals at 50 ms needs about 1 000 calls per second, eight times
what one interpreter serves here.

Fixed schedule, 50 principals, 30 s, three repetitions:

| Interval per principal | Arrivals per second | Cached p50 | Cached p95 | Uncached p50 | Uncached p95 | Server CPU per wall second | Server CPU per call |
|---|---|---|---|---|---|---|---|
| 5 s | 10 | 22.5 | 42.3 (38.2–43.6) | 27.9 | 50.5 (50.5–53.9) | 0.2 | 19.1 |
| 2 s | 25 | 15.9 | 38.5 (36.1–39.0) | 18.6 | 41.1 (38.2–41.5) | 0.3 | 12.3 |
| 1 s | 50 | 12.0 | 23.8 (23.0–24.0) | 15.6 | 30.2 (29.1–35.2) | 0.4 | 8.8 |
| 0.5 s | 100 | 13.4 | 43.4 (35.9–44.1) | 27.9 | 86.1 (83.2–87.7) | 0.8 | 8.0 |
| 0.4 s | 125 | 207.1 | 349.3 (331.6–580.4) | 206.6 | 361.4 (340.7–579.2) | 1.0 | 8.0 |

With 50 connected principals both objectives hold on this host from
10 to 100 calls per second, and fail at 125, the capacity. The rows
with few arrivals are slower than the row with 50: that is the host
effect of section 5.9, visible in the CPU time per call, not a cost
of the product.

### 5.3 Where the time of a request goes

Tool: `stages.py`, wall and thread CPU time around about twenty
functions, none of them inside a loop over items or records. Its cost
is small: with the timers a cached call took 6.0 ms at the median
(without: 6.1), and the CPU times of the stages add up to the CPU
time of the process per call (6.10 against 6.1 ms cached, 8.87
against 8.9 ms uncached). A sampling
profiler inside the process was tried first and rejected: its thread
gets the interpreter lock where another thread gives it up, in system
calls, and it charged the Python code between two system calls to the
system call that followed (it showed 80 per cent in the log write;
the null device as sink then changed nothing). cProfile was not used.

CPU time per call in ms, one principal, back to back, median of three
runs (the range was at most 0.05):

| Stage | Shared server, cached | Shared server, uncached | stdio, mixed |
|---|---|---|---|
| Decision records: note every candidate item | 0.77 | 0.78 | — |
| Decision records: build | 1.00 | 1.05 | — |
| Decision records: serialize and write | 1.63 | 1.64 | — |
| Change check: metadata of every watched path | 1.35 | 1.39 | 1.33 |
| Access set of the principal | 0.03 | 0.03 | 3.18 (`local`) |
| Result cache lookup; assembly on a miss | 0.004 | 2.59 | 1.48 (half of the calls miss) |
| MCP result: text and structured content | 0.45 | 0.47 | 0.46 |
| Kind tables of the principal | 0.35 | 0.35 | 0.00 |
| Authentication (token signature and claims) | 0.12 | 0.13 | — |
| View lookup | 0.06 | 0.09 | 0.00 |
| HTTP and TLS: read head and body, write response | 0.11 | 0.12 | — |
| JSON-RPC: parse, dispatch, encode | 0.08 | 0.09 | 0.11 |
| Session start, thread hand-over, pipeline, cache key, the rest | 0.15 | 0.16 | 0.40 |
| Sum | 6.10 | 8.87 | 6.95 |

The one load of the repository at the start is left out (spread over
the calls of a run it is 0.06, 0.08, and 0.48 ms). The stdio sum is
the mean of a cached and an uncached call (5.4 and 8.5 ms).

- Decision records are 3.4 ms: 56 per cent of a cached call and 39 per
  cent of an uncached one.
- The change check is 1.4 ms on both paths: the metadata of every
  path the load read (795 paths here) is read again at the start of
  every request.
- The TLS handshake happens once per connection: about 0.5 ms of
  server CPU and under 2 ms of wall time; the client measured 2 to 7 ms for
  connecting alone and 8 to 14 ms when 50 connect at once. Record
  encryption is inside the 0.11 ms of the HTTP row.
- Building the view of an access set costs 104 ms of CPU, once per
  access set and served state. The load of the repository costs about
  235 ms of CPU at the start of the server.

With 50 principals in a closed loop (three runs) the CPU time per call
is the same (8.0 ms after the warm-up), and the wall time of a call,
430 ms, is waiting: 418.6 ms (417.7–419.4) of it inside the change
check. The change check holds one lock and gives up the interpreter
lock at every system call, so the 50 requests queue there. This says
where the queue stands, not that the change check is its cause: the
throughput is that of one busy CPU.

### 5.4 Log sink

50 principals, closed loop, 30 s, three repetitions:

| Sink | Calls per second | Cached p95 | Uncached p95 |
|---|---|---|---|
| standard error, a drained pipe | 125.3 (124.8–126.3) | 479.6 (469.4–481.2) | 491.1 (486.6–505.5) |
| standard error, a file | 126.5 (125.4–126.8) | 472.5 (467.2–478.3) | 483.2 (482.4–511.3) |
| `logging.sink = "file"` and `logging.file` | 125.2 (124.6–126.9) | 479.9 (469.9–488.0) | 495.5 (474.9–496.5) |
| standard error, the null device | 127.6 (126.9–127.9) | 466.3 (462.5–476.7) | 468.4 (462.9–485.4) |

The sink does not matter: 2 per cent between the null device and a
pipe. The cost of the records is building and serializing them, not
writing them. The volume matters for the operator: 215 KB per
`get_context`, 27 MB per second at 125 calls per second; the file of
one 30 s run was 828 MB.

### 5.5 Decision records per request

One principal, single calls (`decision-records-per-call.txt`):

| Call | `access.decision` records | Log bytes |
|---|---|---|
| `get_context`, first, cached, or uncached | 500 (425 allow, 75 deny) | 214 825 |
| `get_context` with `kinds: ["Standard"]` | 200 | 85 400 |
| `initialize` (the briefing) | 452 (450 `list`, 2 `get`) | 193 556 |
| `list` of Standards, with or without `limit: 5` | 200 | 84 200 |
| `get` of one Standard | 1 | 423 |
| `tools/list`, `ping` | 0 | 0 |

One record per candidate item and verb, also when the result comes
from the cache and also for items a page does not return. That is the
frozen granularity (section 6, C2). No record is written for an
OntologyExtension through the kind-table lookup: the defect V-05 of
the PK1-P5 verification is not visible.

Before and after the V-05 correction: the PK1-P5 smoke counted 384
records per request for its mix of `initialize`, `get_context`, and
`list` (baseline 4.1). The same tool, run unchanged on this branch
before `tools/perf` changed, reported 384.0 again (its output was not
kept as a file); the table gives the same figure, (452 + 500 + 200) /
3 = 384. The corpus holds no OntologyExtension, so V-05 never added a
record to this number. The 384 were the frozen granularity, not the
defect.

### 5.6 Access sets and the bound of the view cache

The server keeps at most 64 views (and 200 000 items in all views);
beyond that it drops the view used least recently and builds a
dropped view again on the next request of its access set. Closed
loop, two upstreams:

| Principals | Access sets | Seconds × runs | Calls per second | Cached p50 | Cached p95 | Server CPU per call | First call, p50 | Resident memory at the end, MiB |
|---|---|---|---|---|---|---|---|---|
| 50 | 1 (shared) | 30 × 3 | 130.3 (129.1–130.6) | 386.7 | 455.9 (453.7–461.2) | 7.8 | 199 | 104 |
| 50 | 50 | 120 × 3 | 123.0 (123.0–125.0) | 398.4 | 485.0 (454.6–485.2) | 8.2 | 3 195 | 127 (115–127) |
| 50 | 100 | 120 × 3 | 16.4 (16.4–16.4) | 3 137.3 | 5 187.3 (5 177.9–5 294.8) | 62.3 | 5 858 | 143 (143–144) |
| 32 | 64 | 60 × 3 | 122.5 (122.4–123.8) | 257.6 | 306.0 (305.0–309.3) | 8.2 | 3 626 | 127–128 |
| 32 | 65 | 60 × 3 | 100.3 (99.0–101.2) | 312.4 | 409.9 (407.2–430.4) | 10.0 | 3 651 | 129–130 |

With 100 and with 64 or 65 sets a principal rotates through two
identities on its connection, two calls for each in turn.

- Within the bound, different access sets cost little in the steady
  state: 123 against 130 calls per second.
- First request: a view costs 104 ms of CPU. One principal alone waits
  200 to 254 ms for its first call (the idle host makes it slower,
  section 5.9); 50 principals that start together wait 3.2 s at the
  median and 5.8 s at most.
- One access set above the bound costs 18 per cent of the throughput
  (65 against 64). With 100 sets every second call builds a view: 16.4
  calls per second, 62 ms of CPU per call, cached p50 3.1 s and p95
  5.2 s. No call failed or timed out (the request time limit is 30 s).
- Resident memory over time, 50 sets: 58 MiB before the load, 126 MiB
  after 5 s, 115 to 127 MiB at 120 s (maximum 127.8). 100 sets: 56 to 60 MiB
  before, 141 MiB after 5 s, 143 MiB at 120 s (maximum 147.1). Memory
  is bounded and flat over two minutes; a longer run was not made.

### 5.7 Two seconds after a change of the working copy

Found while writing the tools; not on the list of finding 10.

The server treats a watched file younger than two seconds as possibly
changing and loads the repository again on every request until it is
older (reading N-17 of the PK1-P3 baseline).

- stdio, corpus written just before the start (`racy-window.txt`,
  three series): the first ten calls, all identical, took 191 to
  218 ms each for 2.0 s; the eleventh took 5.6 to 5.9 ms. A cached call
  misses its objective for two seconds after every change.
- Shared server, 50 principals on a fixed schedule at 50 calls per
  second, a new modification time on `processkit.toml` at second 10
  (`http-change-during-load.txt`, three runs): the calls scheduled in
  seconds 10 to 22 took 0.6 to 7.2 s at the median per second, 7.4 s
  at most; from second 23 the median was 13 to 59 ms again. No call
  failed. Before the change the median was 10 to 17 ms.

Each load in the window gets a new serial number, and the views are
kept per serial number, so in the window every request also builds
its view again (104 ms), although the content digest is the same.
After the window the backlog and 50 view builds drain at the capacity
of one CPU.

### 5.8 The default request limits

The literal run with the operator defaults (`http-default-limits.json`,
three runs): the first refused call came at second 47.1 to 47.3, with
HTTP 429 for every principal, after 6 000 calls: the server limit of
6 000 calls per minute (100 per second on average). The principal
limit is 600 per minute (10 per second). A closed loop at the stated
latencies means 20 calls per second per principal and 1 000 per
server: twice and ten times the defaults. The limits can be raised to
at most 600 000 per minute for the server.

### 5.9 A host effect: work after a pause is slower

- The same cached stdio call (`stdio-spaced-calls.txt`, three runs):
  back to back 5.4 to 5.5 ms at the median and 5.4 to 5.7 ms of server
  CPU per call; with 50 ms between calls 13.6 to 21.3 ms and 15.8 to
  17.4 ms of CPU; with 0.2 s or 1 s between calls 19.7 to 28.4 ms and
  19.7 to 24.3 ms of CPU.
- A loop of plain Python and `stat` calls without processkit
  (`host-idle-effect.txt`): 4.6 to 4.9 ms back to back, 12.6 to
  19.0 ms with pauses of 50 ms to 1 s.
- One principal on the shared server on a schedule: cached p50 6.1 ms
  in a closed loop, 15.9 ms at 20 calls per second, 32.6 ms at 5,
  33.0 ms at 1.

The CPU time of unchanged work rises three- to fourfold when the
process is mostly idle. The cause was not determined from inside the
container (a virtual machine on a host with unequal cores is a
candidate). It is a property of this host. It makes every result
with pauses pessimistic here, and it means that an agent that calls
once every few seconds sees about 20 to 40 ms on this host where the
back-to-back method shows 6 ms.

## 6. Classification of the causes

Three classes, as finding 10 asks: a product defect inside the
contract; a cost of a design decision (frozen, or a provisional
default of an earlier cycle, named as such); a question of the
measurement method for the owner.

**No product defect against a numbered requirement was found.** No
call failed, timed out, or returned an error in any run except the
refusals of section 5.8, which are the specified limit. C5 and C6 are
costs of choices that the frozen contract does not make; a change
there would be contract-neutral, and the implementation track may
treat them as defects of quality. Reproductions are given for both.

| ID | Cause | Evidence | Class | Reference |
|---|---|---|---|---|
| C1 | The load model: 50 principals without think time ask for about 1 000 calls per second at 50 ms | 5.2: throughput 126 to 132 calls per second for 1 to 50 principals; latency = principals × 7.7 to 8.0 ms; objectives met on a schedule up to 100 calls per second; 5.8: the defaults refuse the closed loop | measurement-method question for the owner | OD-71, plan review M-02; `performance.method.concurrency`; PK-PERF-003 |
| C2 | Decision records: one per candidate item and verb, also on a cache hit; 500 records and 215 KB per `get_context`, 3.4 ms of CPU | 5.3, 5.5; the sink is not the cost (5.4) | cost of a frozen design decision | PK-ACC-026, PK-ACC-053; `access-control@v1` `decision_log.granularity`; reading N-16 (candidates; written on a cache hit); OD-56 |
| C3 | Change check on every request: metadata of every watched path, 1.4 ms, under one lock | 5.3 | cost of a frozen design decision, with a provisional default for the mechanism | PK-MCP-042; `mcp-context-serving@v1` `generations.detection` ("checked at the start of each request; no file watcher is required"); reading N-17 of PK1-P3 |
| C4 | One interpreter: the server uses one CPU of eight | 4.2, 5.2: 1.00 CPU per wall second at every load | cost of a design decision that no requirement states (threads in one CPython process) | no requirement; `src/processkit/server/listener.py` (one thread per connection and per request); belongs to the owner's answer to C1 |
| C5 | The bound of the view cache: above 64 access sets the server builds views per request | 5.6: 122.5 calls per second with 64 sets, 100.3 with 65, 16.4 with 100 (cached p95 5.2 s) | cost of a provisional default of the integration owner; not in the frozen contract | PK1-P5 `plan-amendments.md`, "View cache bounds" (operator keys in `access-control@v2`, if wanted); PK1-P5 verification round 2, W-02; PK-ACC-033, PK-MCP-040 |
| C6 | Two seconds after a change every request loads the repository again, and on the shared server builds its view again | 5.7: stdio cached call about 195 ms for 2 s; shared server at 50 calls per second slow for 13 s, up to 7.4 s per call | cost of a provisional default (the two-second window) and of an implementation choice (views kept per load, not per content digest); not in the frozen contract | reading N-17 of PK1-P3; PK-MCP-042 is kept (no stale result); PK-PERF-002, PK-PERF-003 are missed in that time |
| C7 | stdio builds the access set of the `local` principal on every request: 3.2 ms of the 5.4 ms of a cached call | 5.3 | implementation cost; no objective is at risk | PK-ACC-046; none violated |
| C8 | The reference host: this host is arm64 with 8 CPUs and slows work after a pause | 2, 5.9 | measurement-method question for the owner | A8-03; `performance.method.host` |
| C9 | Points on which the method is silent | 3.1, every row marked "choice" | measurement-method question for the owner | `performance.method` |

Not a cause, checked: TLS (0.1 ms per call, one handshake per
connection), authentication (0.12 ms), the access-set computation on
the shared server (0.03 ms), the log sink, the two upstreams, the
V-05 defect.

### Reproductions for the implementation track

C5, in contract terms. Given a shared server on the corpus with 65
Bindings that give 65 users different access sets, and 32 connections
that call `get_context` in a closed loop, each rotating through its
users. When the 65th access set is in use, then every request of the
access set used least recently builds its view again; throughput
falls from 122.5 to 100.3 calls per second, and with 100 sets to 16.4.

```sh
uv run python tools/perf/server_smoke.py --principals 32 \
  --access-sets 64 --seconds 60
uv run python tools/perf/server_smoke.py --principals 32 \
  --access-sets 65 --seconds 60
uv run python tools/perf/server_smoke.py --principals 50 \
  --access-sets 100 --seconds 120
```

C6, in contract terms. Given a served repository whose watched files
are older than two seconds, and a caller that repeats one
`get_context` call (5 to 6 ms each). When any watched file gets a new
modification time, then for two seconds every call loads and
validates the repository again (about 195 ms each over stdio), with
an unchanged content digest; on the shared server every call also
builds the view of its access set again. Reproduce over stdio: build
the corpus, start `processkit mcp serve --stdio` at once, and time
identical calls for three seconds. On the shared server: 50
principals at one call per second each, then `touch processkit.toml`.

## 7. Migration dry run on the retired installation (FU-15)

`plan.md` asks for this once. A copy of
`archive/processkit-install-20261101` (6 633 files, 48 MB, 6 563
below `context/`), a `processkit.toml` with the content directory
added (the archive holds none), committed in a new Git repository:

```sh
processkit migrate --from v0 --dry-run=server -o json
```

Three runs: 2.11, 2.11, and 2.21 s wall time; envelope 861 851 bytes;
exit code 1, outcome `failed`, 149 items in the plan, 399 diagnostics
(301 `migration.converted-item-invalid`, 64
`migration.unreadable-source`, 26
`migration.leftover-in-content-location`, 8
`migration.unreadable-file`). The outcome is recorded as observed; it
is not judged here.

## 8. What is shown and what is not

Shown, on this host only:

- The corpus of the method exists in both variants, deterministic
  from the seed, with two upstreams fetched and locked by the real
  CLI; the repository serves 500 items with the expected provenance.
- By the literal method the stdio objectives are met with a wide
  margin, with and without upstreams: start 0.3 s of 2 s, cached p95
  6 ms of 50 ms, uncached p95 9 to 10 ms of 500 ms.
- By the literal method, read as a closed loop without think time, the
  shared server misses the cached objective under 50 principals (p95
  469 ms) and meets the uncached one at p95 (476 ms).
- The miss follows from the service time of one interpreter (6 to
  9 ms of CPU per call, 125 calls per second) and the load model, not
  from TLS, authentication, the log sink, or the upstreams. With 50
  principals at up to 100 calls per second in total, both objectives
  are met here.
- The decision records are the largest single part of the service
  time, and they are the frozen granularity; the V-05 defect added
  nothing to the 384 records per request of the earlier smoke.
- Above 64 access sets, and for some seconds after every change of
  the working copy, the shared server is slower by a factor of 8 to
  several hundred.

Not shown:

- That PK-PERF-001 to PK-PERF-003 are satisfied or not satisfied. The
  objectives hold for the reference host (x86_64, 4 vCPU), which this
  host is not; CPU speed, core count, and filesystem differ. With a
  server bound to one CPU the core count matters little, the speed of
  one core much.
- PK-PERF-004: nothing was measured on the reference host or
  recorded in the release evidence.
- The installed wheel, CPython 3.13 and 3.14, the `x509` and
  `trusted-proxy` authenticators, a client over a real network, a
  log sink on a slow disk, more than 500 items, more than two
  upstreams or a chain of upstreams, and a run longer than two
  minutes.
- The cause of the host effect of section 5.9.
- Whether the numbers hold on the commit that WP8-08 freezes: the
  plan repeats WP8-02 and WP8-03 there.

Open for the owner: OD-71 (load model, C1 with C4), OD-56 (decision
records, C2), A8-03 (reference host, C8), the choices of section 3.1
(C9), and two items that earlier cycles recorded as provisional: the
bound of the view cache (C5) and the two-second window (C6).
