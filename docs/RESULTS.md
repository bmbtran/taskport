# Findings

## State-interface control

Command: `python -m taskport.cli --repeats 3 --out experiments/pinned_3x`. Three external tasks, two isolated app processes, three repeats each. See the [summary](../experiments/pinned_3x/report.json), [trial records](../experiments/pinned_3x/trials.jsonl), and versioned manifests in the same directory.

| Measurement | Observation |
| --- | ---: |
| Clean full rewards after privileged state control | 18/18 |
| Untouched full rewards | 0/18 |
| Harmful missing-email faults blocked before rollout | 18/18 |
| Forced harmful counterfactuals below full reward | 18/18 |
| Differential trace divergences on harmful faults | 18/18 |
| Benign unrelated-label states blocked | 9/9 |
| Benign forced counterfactuals with full reward | 9/9 |
| False-positive rate across clean and benign negative controls | 9/27 = 33.3% |
| Fresh-session revalidations after restoration | 9/9 |
| Matched clean rewards and traces across two processes | 9/9 |

The exact initial-state digest is effective on these harmful mutations and overly strict on the measured benign ones. `18 avoided rollouts` refers to blocked harmful trials whose separately forced counterparts earned less than full reward; it is not a measurement of saved wall-clock time.

## Visible-browser experiment

GitHub Actions run `45362416633`, commit `d9302f7`, installed Chromium and ran the visible-UI integration tests. See the [browser summary](../experiments/browser_ci/report.json) and [21 raw trial records](../experiments/browser_ci/trials.jsonl).

| Task | Unmodified reference and target | Repaired runtime |
| --- | ---: | ---: |
| Urgent labeling, star, importance | 6/6 full reward | Not tested |
| Project labeling and archive | 0/6 full reward; every run scored 0.1 | 3/3 full reward |
| Client label creation and assignment | 6/6 full reward | Not tested |

Across the three paired project-task repetitions, the unmodified and patched browser traces contained the same actions while their final folder states differed (3/3). The trace comparator therefore needs final-state evidence to diagnose this class of runtime incompatibility. CI ran all 17 tests successfully, including two browser tests with 21 episodes.

The project task failed because the unmodified UI archived to `all-mail` while its upstream verifier expected `archive`. The one-line patched runtime changed that representation and passed without modifying the benchmark reward. The failure is a concrete task portability/compatibility issue, not an agent planning failure.

The browser runner is deterministic and these results cover one app, three selected tasks, and three repetitions. They do not estimate model-agent success or guarantee the patch generalizes. The labeled browser actions and original reward provide stronger evidence than the state-interface control for actual UI behavior.

## Original setup and held-out diagnosis (2026-11-28)

GitHub Actions run `46197260026` passed 20 tests and executed original setup and reward scripts in disposable task containers for all three selected tasks. Each task's initial `/go` state matched the source literal, and the visible Playwright runner earned 1.0 for urgent and client tasks and the previously documented 0.1 for project archive on the unmodified app. This confirms the executable benchmark path works in CI.

Held-out task `c43f35b6-facb-5bfb-842e-1a9eaebf17c2` was declared in ADR-009 before detector implementation. Run `46198111500` passed 24 tests. The probe clicked Archive on the two visible Social messages and waited for server persistence. Original reward Component 5 reported 0/2 archived: `e6` and `e9` were in `all-mail`, expected `archive`. The generic detector reported `app_reward_contract_mismatch` with before `inbox`, after `all-mail`, expected `archive` for both IDs. Other four subtasks were intentionally untouched, so whole-task reward 0.0 does not measure a complete rollout. The CI artifact `browser-study` contains the reward output and diagnosis JSON; the detector has no ID-specific rule and its negative control does not blame an unrelated Star action. One held-out task demonstrates this failure class, not broad diagnosis accuracy.

CI run `46200218622` passed 28 tests and the repeated state experiment with the digest-pinned Playwright image. Its `browser-study` artifact contains 21 original browser trial trace ZIPs, one held-out trace ZIP, a deliberately failed real-browser trace ZIP with a readable trace payload, the held-out diagnosis, and four container reward logs. The [held-out raw diagnosis](../experiments/heldout/diagnosis.json) is also committed for durable review. A synthetic real-browser failure validates trace retention; it does not claim recovery from every possible process crash.

Reviewer stress test: browser action traces identify emails by subject. A duplicate-subject regression exposed ambiguous attribution. The archive diagnostic now declines to identify an email when the subject is duplicated, returning insufficient evidence. The one held-out task still has distinct subjects; this is a conservative correctness fix, not a second independent diagnosis success.
