# Sparring

A local Haven coaching workspace. Scout explores observed openings. Rehearse runs an editable five-player plan against a learned defence. Compare measures changes in defender presence with matched random seeds.

## Setup

Use Python 3.11+ from the app root. The following tests use only synthetic fixtures.

```sh
uv sync --locked --extra api --extra dev --extra model
source .venv/bin/activate
python -m pytest -q
npm --prefix web ci
npm --prefix web test
```

Use Node 24 and npm for the frontend. For Git review, open the directory containing this README and .git as the project. The licensed data clone stays alongside it.

## Run the coaching app

For a new checkout, first complete the full Haven import, reconstruction, training and Gate 2 steps below. With these artifacts available, build the local index and saved scenarios once. Stop the server and repeat these two Python modules whenever the source data, map, checkpoint, temperature or plans change.

```sh
python -m sparring.webdata
python -m sparring.api
npm --prefix web run build
python -m uvicorn sparring.api:app --host 127.0.0.1 --port 8000
```

Open [Sparring](http://127.0.0.1:8000) or [API docs](http://127.0.0.1:8000/docs). For subsequent starts only the final command is needed. The API serves the production build and private derived data. Keep it on loopback. There is no public authentication layer. During development, run `npm --prefix web run dev` in another terminal for hot reload. Run `npm --prefix web run test:browser` with Chrome installed and the production server running to check keyboard editing, comparisons, preset fallback and narrow screens.

- Scout filters the recorded rounds by team, side, player and pre-round ability. Attack labels require a known opposing team. The denominator includes every filtered round, even if a position is missing. Each area counts at most once per round. Select an opening tendency and choose a round to inspect the first 30 seconds. Markers show last known areas for up to four seconds. Numbers refer to slots on each side.
- Rehearse lets you choose an attacker, time, tool and target area using the map or keyboard controls. Set replaces an existing waypoint at the selected time. Use a route row to select its time and area. Positions change on two-second ticks. Plan routes and cast lines are instructions, while the moving tokens show a sample. The editor permits hypothetical jumps between areas and does not enforce agent-specific loadouts.
- POST /run uses 200 samples, returns 12 trajectories, and reports team setup counts and weighting. Results are cached in memory. After a five-second timeout or request error, only an identical G2 preset loaded at startup can replace a request. The UI marks it as saved. Other plans require the server.
- Compare uses a matched seed. Presence rates use all runs. Area vacancy uses only runs reaching the site. A late hit shortens the observable window. The comparison in percentage points applies when both plans hit in all 200 runs. These results do not predict round wins.

## Local data for eligible hackathon participants

Read the [official licence](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md) before using the data. Keep all feeds and outputs local. Stop using them when the hackathon ends. The project MIT licence covers code only.

For a fresh checkout, run the next block once. Skip it when the adjacent data repository exists.

```sh
export STL_DATA_DIR="../stl-hackathon-2026-grid-starter"
git clone --depth=1 --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git "$STL_DATA_DIR"
git -C "$STL_DATA_DIR" sparse-checkout set --no-cone '/AGENTS.md' '/LICENSE.md' '/README.md' '/meta/' '/val/series.csv'
```

The default directory is the sibling path above. From the app root, fetch and import both Cloud9 rosters, then open the generated local HTML file.

```sh
export STL_DATA_DIR="${STL_DATA_DIR:-../stl-hackathon-2026-grid-starter}"
python -m sparring.grid --paths | git -C "$STL_DATA_DIR" sparse-checkout add --stdin
python -m sparring.grid
python -m sparring.scout
```

Use the same selection on both grid commands, e.g. `--team "Cloud9 GC"` or `--all` for the larger valid Haven set. Scout uses the most recent team selection. The full import has a separate manifest. Only load trusted, locally generated pickle files. Never commit or upload the ignored data directory.

## Haven reconstruction and defensive replay

From the app root with the environment activated, use the same sibling checkout as above.

```sh
python -m sparring.grid --all --paths | git -C "$STL_DATA_DIR" sparse-checkout add --stdin
python -m sparring.grid --all --workers 4
python -m sparring.haven
python -m sparring.audit
python -m sparring.replay
```

Open `data/haven/replay.html` locally. Select one of ten training rounds, scrub the two-second timeline or play at twice real time. Click an area for its neighbours. Toggle routes to inspect the schematic. The browser receives defender views and a density background, with no hidden attacker tracks.

- The importer checks scores and slot counts. Review rejected series in `data/haven/all.json`. Use `--resume` only to continue an interrupted import with unchanged inputs, parser and character index. Never load untrusted caches.
- The oldest 70% of series form the training set, the next 10% are for tuning, and the rest are held out. Rounding is by match count, with ties ordered by series ID.
- The map fits the scale and position of a hand-authored 40-area schematic to training plant clusters. Training positions form the backdrop. Edges represent approximate routes. A sample farther than 12 metres from every centre is unknown. Coverage measures proximity, not callout accuracy.
- Haven sightings require the same area or a direct route with combat in at least three distinct training rounds. This conservative approximation misses some long angles. The raw combat table is retained for comparison. Movement counts are directional and use pairs 1.5–2.5 seconds apart. Visibility can be wrong through walls, during smoke and across floors. Logged attacker casts are assumed observable. Cast aim is approximate.
- A defender position is usable for four seconds. Sightings use attacker samples less than two seconds old. Views carry at most 12 observations from the last 20 seconds. Future labels use a separate function. The audit checks every sample history and compares one midpoint view per round with a replay truncated at that tick.
- For a synthetic PyCharm run, select the project .venv and run the tests above. Leave data, caches and the ignored local HTML out of source control and AI review.

## Interpretation

- Only finished games with valid sessions enter the selection. The importer checks distinct round totals against the official scores.
- Each team row uses its defensive rounds in the selected series. Small samples and repeated rounds within one series limit generalization. Utility frequency includes rounds without that agent.
- Green dots show cast origins for the most frequent pre-round ability. Gold dots show the first sampled positions of Operator holders within ten seconds. The backdrop uses observed XY positions and does not distinguish floors.
- Only high-quality supplement joins supply interpolated aim. Other casts fall back to actor position when present. Ability grouping is partial. The cache preserves original ability IDs.
- This is an offline report for scouting. It contains no estimates of opponent reactions or win probability.

Sparring is not affiliated with or endorsed by Riot Games, Cloud9, JetBrains or GRID.

## Prediction experiment

After reconstructing Haven, install PyTorch into the project environment. Run the following from the app root. These commands use the local caches and replace previous experiment outputs.

```sh
uv pip install 'torch>=2.6'
python -m pytest -q tests/test_3_data.py tests/test_4_model.py tests/test_evaluation.py
python -m sparring.prepare
python -m sparring.train
python -m sparring.evaluate
```

Preparation builds one ignored question file per match. Training selects a checkpoint with the lowest sum of two- and five-second validation cross-entropies, stopping after three unimproved epochs or twelve epochs. It uses Apple MPS when available and otherwise CPU. The first run used PyTorch 2.16.0, batch size 256 and seed 7. Hardware can affect numerical results.

The five-second comparison uses identical scored defenders for Stay, Similar, the transformer and the same transformer with observed events removed. Similar votes over the 25 closest training questions with a matching area, within six seconds of the current clock. A mover is a defender whose scored future area differs from the last known area. The interval resamples whole matches 2,000 times.

Check `data/haven/prediction/training.json` and `results.json` locally. Treat held-out scores as final for this experiment. Any further tuning should use validation matches. Never redistribute the local caches or checkpoint files. Model use is limited to the hackathon project and its permitted period.

## Reactive rotations and Gate 2

With the local checkpoint from training, run these from the app root. Rehearsal and reporting can be repeated without rerunning Gate 2. The validation command writes new local evaluation files, so reserve it for a planned evaluation.

```sh
python -m sparring.gate2
python -m sparring.rehearse --team "G2 Esports" --runs 200 --seed 1
python -m sparring.rotation_report
```

Open `data/haven/prediction/rotations.html` locally. It compares observed occupancy, learned rotations and a rule baseline. The rehearsal section compares holding Mid Window, moving to B Main, and the identical movement with a B flash. Select the first, second or third defender to inspect cumulative arrival rates. Sample counts and assumptions are included in the report.

Each run starts with a setup sampled from training rounds. With n team setups, the probability of using the team's pool is n/(n+15). Otherwise the simulator samples the league pool. It uses one random stream per run and makes simultaneous decisions every two seconds. The setup carries the original agents and loadouts. Defender movement is league-wide. The optional first-contact outcome is a scenario input. The simulator does not estimate fight outcomes.

Gate 2 uses recorded attacker positions, utility, plants, kills and deaths. It initializes defenders from their first positions within six seconds and starts at the first tick when all five samples are available. Logged entry in the preceding two seconds counts even when the attacker has since died. Each observation compares the same living slots with defender samples within one second of the checkpoint. Unobserved slots are excluded from both sides. This estimates aggregate site occupancy conditional on recorded events. It does not validate counterfactual tactics or individual paths.

The model temperature minimizes the largest absolute error across five offsets on tuning matches. The passing threshold is eight percentage points at every offset. The test split does not select the temperature.
