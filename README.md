# TaskPort

A browser agent can click the right button and still fail a task. TaskPort checks whether the problem is the agent's actions or a disagreement between the app and the task's evaluator.

I used four tasks from [CUA-Gym](https://github.com/xlang-ai/CUA-Gym) against its Gmail mock app. A deterministic Playwright script performs visible browser actions, and the tasks' original reward scripts judge the saved state. Keeping the actions repeatable makes an environment failure easier to isolate.

## What I found

The Gmail mock's Archive button saves an email in `all-mail`. One task's reward script expects `archive`. The browser completed the requested actions, but the task scored 0.1 in all six runs on two copies of the unmodified app. Changing that one app transition made the same actions earn full reward in three runs. A fourth task, chosen before I wrote the diagnosis code, showed the same mismatch on two more emails. The [original reward output and diagnosis](experiments/heldout/diagnosis.json) are here.

This is a specific app/reward mismatch, not a general measure of agent performance. The fourth task tested only its archive step, not the full task.

## How to run it

On Linux, install Python 3.12, Node 24, Docker, git, curl, npm, and tar with zstd support. Then run:

```bash
./bootstrap.sh
python -m pip install playwright==1.62.0 requests==2.32.5
python -m playwright install --with-deps chromium
docker build -t taskport-task:playwright-1.62.0 docker/task
TASKPORT_BROWSER=1 TASKPORT_DOCKER=1 python -m unittest discover -s tests -v
```

The original task setup and reward run in a disposable container. Playwright operates the app through its UI. [CI passed 29 tests](https://github.com/bmbtran/taskport/actions/runs/46200612539), including a real-browser test that keeps a trace after a deliberate failure.

For the measurements and raw trials, see [results](docs/RESULTS.md). The [decision record](docs/ADR.md) explains the design, and [failed attempts](docs/FAILURES.md) records what changed along the way.

This is a study of one mock app, three complete tasks, and one partial task. The browser policy is task-specific. The container uses host networking, so it should not be used to run arbitrary untrusted scripts or credentials.
