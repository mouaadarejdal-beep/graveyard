# Public GitHub scanning on Fedora

## Run locally

Use the existing Graveyard Python 3.13 virtual environment and the built React dashboard.
The tested host is Fedora 45 x86-64 with Bubblewrap 0.13.1, systemd 262, Git, socat,
Fedora's CA trust bundle, unprivileged user namespaces and a cgroup v2 user manager.
From the checkout, run the offline tests in your regular logged-in user session.

```bash
GRAVEYARD_TEST_FEDORA=1 .venv/bin/pytest backend/tests -q
npm --prefix frontend run build
GRAVEYARD_PUBLIC_SCAN=1 .venv/bin/uvicorn graveyard.app:app --host 127.0.0.1 --port 8000
```

Use a single server process. Open `http://127.0.0.1:8000`. A successful probe makes
the intake badge read **Public GitHub scanning** and enables **Check repository**.
The health endpoint returns `stage=restricted_worker` and `scanning_enabled=true`.
Restart without the environment flag for fixtures only. A fresh backend generates a
new session token and clears its three retained reports.

If the badge stays in fixture mode, run the Fedora worker tests directly to identify
the failing boundary. A missing user service bus, required executable, runtime
library, CA bundle or effective kernel limit prevents the startup probe from passing.
A shell that prohibits user service IPC or namespace creation can run the fixture
mode. Use a normal Fedora login session for the public worker.

```bash
GRAVEYARD_TEST_FEDORA=1 .venv/bin/pytest -v backend/tests/test_public_worker.py
```

## Isolation and acquisition

The earlier API returned 503 for every request without a fixture selector, the host
acquisition controller rejected every public identity, and the browser always
advertised fixture mode. Git configuration and process-group termination in the
fixture runner provided no filesystem, network or process-tree isolation.

The API now admits a validated identity only after opt-in and a successful offline
probe. One job slot covers acquisition, analysis and cleanup. Each public job
starts a transient user service that reads its own effective kernel limits before
executing Bubblewrap. Git, its HTTP helper and the full analyzer run inside fresh
user, mount, network, PID, IPC, UTS and cgroup namespaces. The worker uses UID
65534 inside its user namespace, drops capabilities, denies nested user namespaces
and has a read-only root. The worker receives selected read-only Git, socat, Python
and application files, Fedora's library directory, a private tmpfs and its own
broker socket. Host home, system configuration, credential stores, runtime sockets,
procfs, sysfs and the repository checkout are absent. The application package itself
is mounted read-only. A minimal environment and disabled Git system/global
configuration keep credential helpers, askpass, proxy settings and URL rewrites out
of acquisition.

Git uses its private loopback interface to reach a Unix-socket broker. Only the
broker resolves and connects to github.com. It checks the DNS answers for public
addresses, pins a numeric address for each TLS connection and verifies the
github.com certificate against Fedora's CA bundle. It reconstructs two allowed
requests for the validated owner and repository, ref discovery and upload-pack.
Client authorization, cookies, arbitrary headers and upstream redirects are excluded.
The broker has a 192 MiB address-space limit. The worker service allows Unix, IPv4
and Netlink sockets for local IPC and namespace setup.
The operator must trust Fedora's resolver, CA store, kernel, runtime packages and
local application installation.

The fixed clone requests one branch with no tags, checkout or recursive submodules.
Git fsck and the existing history analyzer use the pinned commit. No source files
are checked out, imported or built. Protocols are denied for subsequent Git analysis.
Reports identify the GitHub URL, SHA, ref, history scope and scan-time reference.
Score and the three pending classifiers retain their existing unavailable status.

## Limits and cleanup

| Scope | Enforced setting or test |
|---|---|
| Git and analyzer service | 768 MiB cgroup memory, zero swap, 32 tasks including threads, one CPU of quota. The launcher reads the effective cgroup v2 files each run. The offline probe also forks bounded sleeping children until the kernel rejects a fork. |
| Worker storage | 512 MiB tmpfs shared by the object store, Git home and temporary data. The probe checks filesystem size and requires ENOSPC on an oversized allocation. |
| Job time | 120-second shared wall budget with time reserved for termination. An independent systemd runtime deadline and control-group termination bound detached descendants. Stop/reap confirmation can add a short cleanup grace. |
| Transfer | At most 32 MiB of upstream Git HTTP response bodies delivered across all requests. Declared oversize lengths are rejected before streaming. Streaming counts bytes, with one byte of lookahead for an unknown length. Up to 16 broker connections and 128 KiB per request body. |
| Git and report | 5 MiB captured output budget, 10,000 tracked entries, 1,000 history commits and 100,000 path visits. The current detectors require no source blob reads. A limit can stop even a valid repository with no report. |
| Lifetime | The clone exists only in the worker tmpfs. Normal and handled failure paths remove the private host broker socket directory. A backend crash can leave a socket pathname. Service runtime limits and the broker's own alarm bound orphan lifetime. |

The body counter excludes DNS, TCP/IP, TLS, HTTP headers/framing, already-buffered
data and retransmissions. Total wire traffic has no hard byte guarantee. CPU and
memory verification reads the effective kernel controls. The suite exercises disk
and process exhaustion, a stalled clone with descendants and cleanup. Kernel or
Git compromise, host power loss and arbitrary Fedora configurations are outside the
tested evidence.

## Observed verification on 17 November 2026

With Fedora integration enabled, all 258 backend tests passed. All 17 frontend
tests, TypeScript type checking, the production build, Ruff lint and format checks
and the Git whitespace check passed.

The Fedora integration suite cloned a generated hostile repository over the real
worker and broker socket using an offline smart HTTP upstream. It checked the pin,
the symlink exclusion, the execution marker and cleanup. A second integration test
stalled Git at the broker, reached the deadline and verified the transient service
was inactive and the socket directory removed. Broker tests covered nonpublic DNS
answers, forbidden paths and methods, redirect and authentication responses, header
stripping, and oversized bodies both with and without a declared length.

After the offline checks, a disposable Firefox profile submitted
`https://github.com/octocat/Hello-World` on the built loopback dashboard. Firefox
rendered the repository name, pinned SHA, findings explorer and JSON download. The
export identified `refs/heads/master` at `7fd1a60b01f91b314f59955a4e4d4e80d8edf11d`,
full ancestry for that commit, one tracked file and one Tombstone for `README`.
The report was partial with no score. An initial TLS setup failure identified the
Fedora CA path correction. Startup now checks that the configured CA bundle loads.

## Changed files for public scanning

| Area | Files |
|---|---|
| Fedora boundary and transport | `backend/src/graveyard/public_worker.py`, `worker_launcher.py`, `worker_entry.py`, `github_broker.py` |
| Existing scan path | `backend/src/graveyard/app.py`, `jobs.py`, `pipeline.py`, `git_process.py`, `repository_acquisition.py` |
| Dashboard | `frontend/src/App.tsx`, `report.ts`, `report.test.tsx` |
| Backend verification | `backend/tests/test_public_worker.py`, `test_app.py`, `conftest.py` |
| Launch and architecture documentation | `README.md`, `docs/PUBLIC_SCANNING.md`, `docs/ARCHITECTURE_GUIDE.md` |
| Links from earlier fixture records | `docs/SETUP.md`, `docs/REPOSITORY_ACQUISITION.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/FINAL_AUDIT.md` |
