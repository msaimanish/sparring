# PyCharm review checkpoint

Completed December 30, 2026 in PyCharm AIR with Junie Lite. The review was read-only and used synthetic fixtures. The original requested scope follows.

```text
Review sparring/dataset.py, sparring/prepare.py, sparring/haven.py, sparring/baselines.py, sparring/train.py, sparring/model.py, sparring/evaluate.py and sparring/score.py. Check chronological series splits, training-only preprocessing, validation checkpoint selection, paired five-second examples, mover filtering, event removal and match bootstrap intervals. Run .venv/bin/python -m pytest -q tests/test_3_data.py tests/test_4_model.py tests/test_evaluation.py. Work only inside the app repository using synthetic fixtures. Do not open GRID files, local data caches, real match outputs or weights. Do not edit or commit. Report checks run, separate confirmed bugs from unverified concerns and include file locations, a reproduction, expected and actual behavior and a proposed regression test for each finding.
```

## Findings and decisions

- Junie reproduced the empty movement group failure in `sparring/evaluate.py` after the original 11 tests passed. Independent reproduction raised an empty-mean warning followed by a bootstrap error. We kept the bootstrap input checks and handled the unsupported subgroup in the evaluator. Missing movement evidence cannot pass either movement check.
- The same-day boundary warning is a limitation of day-level ordering. The synthetic split test verifies whole series and deterministic tie breaking. We did not change the original split or rerun the held-out evaluation.
- Independent checks found a division by zero when a training or validation split lacks all labels for one horizon. The epoch now rejects this before optimization. Evaluation reports absent metrics without nonfinite JSON values.
- Junie reported no confirmed issue with training-only fitting, checkpoint selection, paired predictions, event removal or match resampling. This code review did not verify real data contents or weights.

## Verification after the patch

```sh
.venv/bin/python -m pytest -q tests/test_review.py tests/test_3_data.py tests/test_4_model.py tests/test_evaluation.py
```

All 16 passed. The full suite passed 54 tests. Seven simulator tests still raise `NotImplementedError` and belong to the next phase.
