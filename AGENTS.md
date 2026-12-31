# Sparring development workflow

Codex implements features. At each completed milestone below, tell the user
which JetBrains IDE to open and provide a single ready-to-paste Junie prompt.
Combine the shared instructions with the relevant task and name the actual
files and test command. Continue independent work without editing files under
active Junie review. Do not repeat a completed review.

## Shared Junie instructions

Work only inside the app repository. Use synthetic fixtures only. Do not read
GRID files, local data caches, real match outputs or weights. Review without
editing files or committing. Report reproducible findings with file locations,
expected and actual behavior, and a proposed regression test for each. Say
which checks you ran and distinguish unverified concerns from confirmed bugs.

## Checkpoints

1. PyCharm, feed parser after synthetic tests pass. Check rollback handling,
   partial states, death timestamps, duplicate samples and missing supplements.
2. PyCharm, state reconstruction. Test whether changing future samples or
   hidden attacker positions can alter a defender's earlier view.
3. PyCharm, model evaluation. Check chronological splits, training-only
   preprocessing and whether baselines score the same examples.
4. PyCharm, simulator. Check simultaneous movement, reproducible random seeds,
   and identical routes in the flash-only comparison. Profile on Yard.
5. WebStorm, frontend. Check keyboard access, rendering during timeline
   scrubbing and separation of observed counts from simulated outcomes.
6. PyCharm, release. Check clean installation and the synthetic demo using
   only documented steps. Check for missing setup instructions.

After the user shares Junie's response, verify findings locally, review fixes
and record actual outcomes in docs/AI_SHOWCASE.md and docs/log.md. Keep any
screenshots free of private data. Never invent tool use or measured gains.
