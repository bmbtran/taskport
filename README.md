# TaskPort

TaskPort tests whether externally defined CUA-Gym tasks survive transfer between independently initialized Gmail mock runtimes. It includes two explicitly different execution modes: a state-interface control and visible browser actions. A third, versioned runtime tests a one-line repair for an upstream browser/reward incompatibility. The browser script is deterministic; these are **not model-agent success rates**.

## Reproduce

Requires Python 3.12, Node 24 or compatible, npm, git, curl, tar with zstd, and access to GitHub, Hugging Face, and npm. Run from the repository root:

```bash
./bootstrap.sh
python -m unittest discover -s tests -v
python -m taskport.cli --repeats 3 --out experiments/reproduction
```

`bootstrap.sh` pins CUA-Gym-Hub to commit `53205689c3d88078c1375f76466d5bd799478828` and verifies the task archive SHA-256 `2198e335a8670297cad10405e58b06f3ee7acd8cceaf2d572a5c005e3736f79e`. It installs the three selected tasks and one predeclared held-out task into `.cache/external/tasks`, creates reference and target runtime directories, and applies a narrowly scoped archive patch in a third directory. Source and npm dependencies remain outside git.

For the complete browser and original-script tests, use a Docker and Chromium capable Linux host:

```bash
python -m pip install playwright==1.62.0 requests==2.32.5
python -m playwright install --with-deps chromium
docker build -t taskport-task:playwright-1.62.0 docker/task
TASKPORT_BROWSER=1 TASKPORT_DOCKER=1 python -m unittest discover -s tests -v
```

GitHub Actions performs this and uploads `browser-study` with 21 browser traces, the held-out diagnosis and trace, and original setup/reward logs. The local execution sandbox used during development denied Chromium's process socket and had no Docker, so the default local test command skips four browser/Docker tests. The published [browser results](experiments/browser_ci/report.json) and [raw trials](experiments/browser_ci/trials.jsonl) came from CI. CI run `46198667469` passed all 27 tests and the state experiment.

## What each stage measures

1. **External task contract:** read `task.json`; parse a literal state for the lightweight state control; run original URL-materialized setup and reward scripts in a disposable container for the browser integration; record task instruction, initial digest, source hashes, application pin, and permitted interface.
2. **Preflight:** reject missing required state or mismatched version before execution. The state control also tests two harmful missing-email faults and a harmless added-label change against the original reward.
3. **Execution:** the state control uses the mock's privileged `/post` API; the browser runner reads rendered sender/subject/snippet text and clicks label, star, important, and archive controls. Their manifests mark the two interfaces separately.
4. **Independent verification:** invoke the upstream `reward.py` after each trial using the same isolated task session; compare state-operation or browser-action traces across runs. The state control uses a private copied reward script, while the Docker integration runs the original task scripts with only the URL placeholder materialized.
5. **Repair validation:** the unmodified UI archives to `all-mail`, whereas one upstream reward demands `archive`. A third runtime changes only that UI archive transition and runs the same task and original reward again.

6. **Held-out diagnosis:** a fourth task archives two Social emails on the unmodified app. The original reward rejects their `all-mail` final folder, and a task-ID-free checker combines reward criteria, visible action trace, and server state to name the mismatch. This is a subtask probe, not a full-task score.

See [state experiment results](experiments/pinned_3x/report.json), [browser results](experiments/browser_ci/report.json), [held-out raw diagnosis](experiments/heldout/diagnosis.json), [architecture decisions](docs/ADR.md), [research sources](docs/RESEARCH.md), [findings](docs/RESULTS.md), [failed attempts](docs/FAILURES.md), and [first-principles tutorial](docs/TUTORIAL.md).

## Limits

Three purposively selected full tasks and one held-out subtask from one mock app do not estimate general task portability. The browser runner follows a deterministic task-specific policy using visible rows; no model agent chooses actions. Two baseline processes use identical pinned app code; the repaired third process is the controlled code-version difference. Exact-state preflight detects the missing-email faults but blocks benign added-label states too. First trace divergence identifies a symptom, not a proven root cause. A repair success means the original reward passed in a fresh session of the patched app; it does not automatically migrate an in-progress session. The task container uses host networking to reach the mock app, so it is not a safe sandbox for arbitrary untrusted benchmark scripts.
