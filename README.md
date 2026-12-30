# Sparring

A local VALORANT scouting prototype for Haven. Scout shows defensive Operator possession and pre-round utility. Rehearse and Compare are planned next. The first comparison helper separates a route change from a flash on the same route. No simulation or model results are shown in Scout.

## Setup

Use Python 3.11+ from the app root. The following tests use only synthetic fixtures.

```sh
uv venv
source .venv/bin/activate
uv pip install -e '.[dev]'
python -m pytest -q tests/test_0_yard.py tests/test_1_maps_feed.py tests/test_feed_edges.py tests/test_compare.py tests/test_scout.py tests/test_substitutes.py tests/test_2_state.py tests/test_3_data.py tests/test_defence.py tests/test_haven.py -k "not baselines"
```

The full suite also exercises unfinished starter modules for baselines, policies and simulation. PyTorch is optional and is not needed for import.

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
