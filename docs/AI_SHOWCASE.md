# Testing Sparring with PyCharm

## December 30, 2026

We opened the Sparring project in PyCharm with the project Python 3.12 virtual environment. From the IDE's Run action we ran `tests/test_4_model.py`. All three tests passed. They check the reference model sizes, that reordering defenders reorders their predictions, and that changing a padded event leaves predictions unchanged. These tests use synthetic Yard rounds.

We also invoked PyCharm's bundled pytest runner from the terminal. It passed 46 selected tests, excluding the unfinished simulator. An earlier baseline check had shown why exact reference results matter. Two unknown positions were being counted as a shared teammate location. Restricting matches to living teammates in known areas reproduced the reference accuracy and bootstrap interval.

Codex implemented the changes and ran local PyTorch training. Junie then reviewed the evaluation code in PyCharm AIR using synthetic fixtures only.

## What Junie found

All 11 requested tests passed. Junie tried a case the suite missed by giving the evaluator two predictions and no defenders who changed area. The evaluator attempted to average an empty group and bootstrap an interval with no observations. That prevented it from reporting even the valid overall scores.

We reproduced the failure independently and adopted Junie’s suggestion. The report now preserves the overall scores, shows zero movers, omits unsupported intervals and fails both movement checks. Codex implemented the patch and added a regression test. Junie made no edits.

Junie also flagged same-day matches crossing split boundaries. We kept the documented date and series ID ordering, added a test for tied dates and preserved the original holdout. This groups entire matches, but does not establish which same-day match started first.

[Review scope and verification](MODEL_REVIEW.md)

## Simulator review in PyCharm AIR

Junie ran the 15 synthetic tests for simultaneous movement, first contact, seeded replay, batching, matched scoring and controlled plans. All passed. Junie then profiled 200 rule-based Yard runs with an all-visible test matrix and a 32-second horizon. Its instrumented run took 0.566 seconds. Movement updates and threat scoring accounted for much of that time. This measurement covers the rule baseline only.

Junie flagged a boundary case in the Gate 2 scoring window. A living defender at second 10 could die at 10.5 and still have an invalid 10.8 sample counted. We reproduced the issue synthetically, verified locally that the tuning and test caches contained no post-death samples, and rejected invalid samples before choosing the nearest observation. A valid earlier sample remains usable. Junie reviewed only synthetic inputs and made no edits.

Separately, Codex found that a defender winning first contact could erase a lone attacker's entry from the summary. We now preserve the contact time. Regression tests cover both fixes. The complete suite passed all 71 tests.

## Frontend review

WebStorm 2026.3.2 opened and inspected the web project through its offline inspector after its desktop window stopped responding. Its CSS warnings concerned fractional pixel lengths and an allegedly unused token selector. The SVG player labels in Board.tsx use that selector.

Junie Lite ran in PyCharm AIR against the web source and synthetic tests. It reported three passing tests and found no confirmed scrubbing or observed-versus-simulated labeling bug by inspection. It flagged pointer-only SVG editing as a possible accessibility issue and suggested a keyboard test. Junie did not run a browser or edit files.

Codex verified the equivalent controls in Chrome and added web/tests/browser.mjs. The test uses keyboard input to change a waypoint, add and remove utility, delete a waypoint, run a simulation and compare results. We also paginated long lists of tendencies, exercised the fallback with the simulation endpoint blocked and checked phone widths. A screen reader audit remains outstanding.
