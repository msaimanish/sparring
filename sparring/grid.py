"""Local Haven import. Run with python -m sparring.grid from the project root."""
import argparse
from collections import Counter
import csv
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import os
from pathlib import Path
import pickle

import zstandard

from .feed import read_rounds

DATA = Path(os.environ.get("STL_DATA_DIR", "../stl-hackathon-2026-grid-starter"))
CACHE = Path("data/haven")
KINDS = {name: kind for kind, names in {
    "trap": "alarmbot trapwire trademark sonic-sensor shear",
    "flash": "blindside curveball flash-drive arc-rose paranoia guiding-light flashpoint",
    "smoke": "sky-smoke cloudburst dark-cover cyber-cage poison-cloud nebula-dissipate",
    "recon": "owl-drone recon-bolt spycam haunt zero-point trailblazer",
}.items() for name in names.split()}


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def haven_games(root):
    return [r for r in rows(root / "meta/games.csv") if r["title"] == "val"
            and r["map"].lower() == "haven" and r["session_valid"] == "True"
            and r["finished"] == "True"]


def import_game(root, game, index, agents):
    sid, gid = game["series_id"], game["game_id"]
    meta = {gid: dict(match_id=sid, date=game["started_at"][:10], valid=True)}
    casts = []

    def lines():
        with zstandard.open(root / index["file"], "rt", encoding="utf-8") as stream:
            yield from stream

    with zstandard.open(root / index["ability_supplement"], "rt", encoding="utf-8") as sup:
        rounds = read_rounds(lines, sup, meta, KINDS, agents, casts=casts)
    expected = int(game["team1_score"]) + int(game["team2_score"])
    if len(rounds) != expected or len({r.round_id for r in rounds}) != expected:
        raise ValueError(f"{sid}: expected {expected} distinct rounds, got {len(rounds)}")
    for r in rounds:
        if r.end <= 0 or not all(r.samples.values()):
            raise ValueError(f"Incomplete round {r.round_id}")
        if any(e.t > r.end for e in r.events):
            raise ValueError(f"Event after round end in {r.round_id}")
    return rounds, casts


def cache_game(job):
    game, entry, agents, resume = job
    sid = game["series_id"]
    path = CACHE / f"{sid}-{game['game_id']}.pkl.gz"
    try:
        if resume and path.exists():
            with gzip.open(path, "rb") as inp:
                rounds, casts = pickle.load(inp)
        else:
            original = agents.copy()
            rounds, casts = import_game(DATA, game, entry, agents)
            if original != agents:
                raise ValueError("Unindexed character")
            tmp = path.with_suffix(".tmp")
            with gzip.open(tmp, "wb", compresslevel=2) as out:
                pickle.dump((rounds, casts), out)
            tmp.replace(path)
    except (ValueError, KeyError) as exc:
        return None, str(exc)
    counts = Counter(games=1, rounds=len(rounds), samples=sum(len(h) for r in rounds for h in r.samples.values()),
                     kills=sum(len(r.deaths) for r in rounds), casts=len(casts),
                     setup_casts=sum(c["t"] < 0 for c in casts),
                     interpolated=sum(c["interpolated"] for c in casts))
    return path.name, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team", help="Exact team name. Default selects both Cloud9 rosters")
    parser.add_argument("--all", action="store_true", help="Select every valid Haven game")
    parser.add_argument("--paths", action="store_true", help="Print paths for git sparse-checkout add --stdin")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true", help="Reuse local games from the same parser and index")
    args = parser.parse_args()
    teams = {args.team} if args.team else {"Cloud9", "Cloud9 GC"}
    games = haven_games(DATA)
    index = {r["series_id"]: r for r in rows(DATA / "val/series.csv")}
    agents = {name: i for i, name in enumerate(sorted({r["character_id"] for r in
              rows(DATA / "meta/characters.csv") if r["title"] == "val"}))}
    selected = [g for g in games if args.all or teams & {g["team1_name"], g["team2_name"]}]
    if not selected:
        parser.error("No matching valid Haven games")
    paths = sorted({index[g["series_id"]][k] for g in selected for k in ("file", "ability_supplement")})
    if args.paths:
        print("\n".join("/" + p for p in paths))
        return
    missing = [p for p in paths if not p or not (DATA / p).is_file()]
    if missing:
        parser.error(f"Missing {len(missing)} files. Fetch the selection using --paths first.")
    CACHE.mkdir(exist_ok=True, parents=True)
    totals = Counter()
    report = []
    rejected = {}
    jobs = [(g, index[g["series_id"]], agents, args.resume) for g in selected]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for game, (name, info) in zip(selected, pool.map(cache_game, jobs)):
            if name is None:
                rejected[game["series_id"]] = info
                continue
            totals.update(info)
            report.append(name)
            if len(report) % 20 == 0:
                print(f"{len(report)} verified", flush=True)
    if not report:
        parser.error(f"No games imported: {list(rejected.values())[:2]}")
    manifest = dict(files=report, agents=agents, totals=totals, eligible=len(games), rejected=rejected)
    dest = CACHE / ("all.json" if args.all else "manifest.json")
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2))
    tmp.replace(dest)
    print(json.dumps(totals), "Rejected:", len(rejected))


if __name__ == "__main__":
    main()
