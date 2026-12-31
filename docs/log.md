# Build log

One entry per work package: what broke, how you found it, what you learned.


## 2026-12-30

- Set up the Python environment and isolated licensed data in a sibling sparse checkout. The synthetic Yard digest matched.
- Implemented area and aim lookup plus streaming GRID import. Pre-round utility would disappear if ingestion started only at freeze end. Preserved setup casts separately. Sorted and deduplicated samples after observing timestamp reversals.
- Added an observed scouting report with round denominators and a synthetic control for a route-only versus route-plus-flash comparison. No model inference yet.
- Extended the local import to all eligible Haven series. Inactive substitutes and reversed round wins explained score and roster mismatches. Added synthetic tests for both.
- Implemented match-level splits, time-bounded defender views, targets, movement and combat tables. Compared midpoint views with truncated histories in the local audit.
- Fitted a 40-area layout to training plant clusters. A replay exposed false opening sightings from distant combat pairs. Restricted Haven sightings to the same area or adjacent areas with repeated combat and tested the spawn case.
- Verified the offline replay with headless Chrome at desktop and mobile widths. PyCharm points at the project environment. Junie review was pending at the replay milestone.
- Reproduced the Yard Stay and Similar reference scores after excluding unknown and dead teammates from overlap counts. Verified the bootstrap interval with the synthetic test.
- Used PyCharm's native Run action on tests/test_4_model.py. All three transformer tests passed. Separately, PyCharm's command-line pytest runner passed 46 selected synthetic tests. Junie review followed after training.
- Trained a two-head transformer and evaluated Gate 1 once on the reserved test matches after validation selection. The local report and checkpoints stay in the ignored experiment directory. Full rollout validation remains pending.

- Ran the model review in PyCharm AIR with Junie Lite. Junie passed 11 tests and reproduced a crash for zero moving defenders. Independently verified the bug, retained valid overall scores and made unsupported movement checks fail. Also protected against missing horizons and tested same-day series ordering. All 16 review tests passed after the patch. The seven simulator tests are still pending. See [review decisions](MODEL_REVIEW.md).
- Built simultaneous rotations, batched inference and controlled rehearsals. Verified the original Yard trace, both 200-run reference summaries and all five logged Gate 2 percentages. Selected temperature on tuning matches before the single held-out run. The validation report stays local.
- PyCharm AIR Junie passed 15 rollout checks and profiled Yard. Reproduced the possible post-death observation and an independent lone-entrant hit bug. Neither affected the measured results. Fixed both and verified all 71 tests. The isolated B flash rehearsal showed little difference.

- Built the local FastAPI app and React production bundle. Checked indexed round identities and roster sizes for all teams. Cross-checked G2 defensive utility origins and Operator possession against the trusted import. Model inference uses CPU and the Gate 2 temperature. The saved presets, model and observed data stay outside Git.
- WebStorm completed offline source inspection. PyCharm AIR Junie reviewed the frontend and ran three synthetic tests. Verified keyboard alternatives in Chrome and added a regression workflow. All 82 Python tests passed.
