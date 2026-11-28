# TaskPort

**Question:** When a computer-use task fails in an environment, did the agent make a mistake, or did the app and evaluator disagree?

TaskPort runs externally defined CUA-Gym Gmail tasks with visible Playwright actions and the original reward scripts. The reference policy is deterministic so an app/reward mismatch can be studied without model variance. This is a small compatibility experiment, not a model-agent benchmark or a general-purpose sandbox.

## The finding

The unmodified Gmail UI's Archive control stores `folder: "all-mail"`. One CUA-Gym task's original reward requires `folder: "archive"`. The browser performed the requested actions, but the task scored **0.1 in all six trials** across two separately initialized copies of the same pinned app. A guarded one-line app change made the same action sequence score **1.0 in three trials**. A fourth, predeclared task reproduced the archive mismatch on two Social messages before diagnosis code was added. Its [raw reward and diagnosis](experiments/heldout/diagnosis.json) show exactly which final-state values disagreed.

| Check | Result | What it establishes |
| --- | --- | --- |
| Original setup/reward in task containers; visible actions in Playwright | Three selected tasks produced the expected outcomes in CI | The executable benchmark path works, including the known archive failure |
| Paired unmodified versus patched app | Same actions, different final folder and reward in 3/3 pairs | The app/reward contract caused this failure |
| Held-out Social archive subtask | Original reward: 0/2 archived; detector: two `all-mail` versus `archive` mismatches | This failure class occurred outside the original three tasks |

The held-out probe performed **only one of five requested subtasks**. Its total reward of 0.0 is not a full-task success rate. The detector recognizes this particular archive criterion, not arbitrary reward logic. It refuses to identify an email when subjects are duplicated.

## Review in five minutes

1. Read the [raw held-out reward and diagnosis](experiments/heldout/diagnosis.json).
2. Inspect the [browser action path](taskport/browser.py), [original-script container](taskport/sandbox.py), [narrow diagnosis](taskport/diagnosis.py), and [guarded repair](taskport/repair.py).
3. Check the [measurements and limitations](docs/RESULTS.md), [failed attempts](docs/FAILURES.md), and [architecture decisions](docs/ADR.md). The [tutorial](docs/TUTORIAL.md) explains the system from first principles.

## Reproduce

On a Docker and Chromium capable Linux host with Python 3.12, Node 24, npm, git, curl, and zstd-enabled tar:

```bash
./bootstrap.sh
python -m pip install playwright==1.62.0 requests==2.32.5
python -m playwright install --with-deps chromium
docker build -t taskport-task:playwright-1.62.0 docker/task
TASKPORT_BROWSER=1 TASKPORT_DOCKER=1 python -m unittest discover -s tests -v
python -m taskport.cli --repeats 3 --out experiments/reproduction
```

`bootstrap.sh` pins the upstream app commit and checks the task archive SHA-256. The Dockerfile pins the matching Playwright image by digest. [GitHub CI](https://github.com/bmbtran/taskport/actions/runs/46200218622) passed 28 tests and uploaded 21 browser trial traces, the held-out trace, and a deliberately failed real-browser trace. The state-interface experiment uses privileged mock endpoints as a separate control; it is never counted as browser execution.

## Boundaries

- One mock app, three selected full tasks, and one held-out subtask do not establish population-level accuracy. The browser policy is task specific and deterministic.
- Exact-state preflight blocked 18/18 injected harmful trials but also blocked 9/9 reward-preserving added-label controls. It needs semantic validation before broader use.
- The task container is disposable and resource limited, but uses host networking to reach the app. Do not run arbitrary untrusted task scripts or credentials in this configuration.
- The app patch fixes this pinned contract; it does not prove how other mail apps should represent archived messages.
