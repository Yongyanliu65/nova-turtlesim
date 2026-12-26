# Experiment attempt log and acceptance status

## Verified evidence: original A/B pair

The supplied repository snapshot (2d73de338a8a173ab86121524669e784069c19f5)
contains experiment_A and experiment_B. The independent audit uses the actual
uncompressed SQLite files. See the original_pair directory for text/JSON
reports and the strict comparator's test output.

The strict verdict is FAIL, with counts and CDR payload multisets passing.
Sequence failure and timestamp regressions remain unresolved.

## Additional attempts reported by the experimenter

| Method | Reported result | Evidence status |
|---|---|---|
| Repeated recording/replay attempts | Strict order still did not pass | Reported; individual bags/logs not provided |
| Slower recording/replay tests | No successful strict result reported | Reported; exact rate/commands not provided |
| Forced ordering | Strict verification still unsuccessful | Reported; exact implementation not provided |
| Reliable QoS | Configuration file present in supplied repository | YAML verified; exact use in each run not independently established |

These entries summarize reported methods, not four verified independent
trials. Do not invent dates, rates, per-run counts, screenshots or root causes.
If individual logs or bags already exist, preserve them in a uniquely named
trial folder and populate the template. There is no need to repeat a run
solely because its result is FAIL if existing evidence is available.

## Independent repetition tracking

| Trial | Original/live recording | Replay/rerecord | Strict report | Observation |
|---|---|---|---|---|
| Original pair | Bag A available | Bag B available | FAIL (verified) | Not supplied |
| Additional independent trial 2 | Pending evidence | Pending evidence | Pending | Pending |
| Additional independent trial 3 | Pending evidence | Pending evidence | Pending | Pending |

If the original pair is counted as one independent run, two additional
complete evidence bundles establish three documented repetitions. If a
rubric requires three successful strict passes, this result does not satisfy
that stronger requirement. Record failures as failures.

## Acceptance checklist

- [x] Original simulator was operated in earlier Onramp testing.
- [x] Four target topics are present in both original bag databases.
- [x] SQLite data and bag metadata were inspected.
- [ ] Save a clean isolated replay node graph and genuine replay observation.
- [x] Compare original and replay counts, exact content and chronological order.
- [ ] Establish a supported root cause (candidate explanations only so far).
- [ ] Preserve three independent complete trial evidence bundles.
- [x] Document complete reproduction commands and expected outcomes.
- [ ] Verify reproduction on a local or independent clean runtime environment.
