"""Local coaching API. Run from the repository root, behind a private boundary."""
from functools import lru_cache
import json
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .gate2 import load_net
from .haven import load
from .prepare import RUN
from .sim import Setup, many, summary
from .types import Plan
from .webdata import ROOT

app = FastAPI(title="Sparring", version="1.0")
DIST = Path("web/dist")
lock = Lock()
Time = Annotated[int, Field(strict=True, ge=0, le=30, multiple_of=2)]
Area = Annotated[int, Field(strict=True, ge=0, lt=40)]
Slot = Annotated[int, Field(strict=True, ge=5, le=9)]
Route = Annotated[list[tuple[Time, Area]], Field(min_length=1, max_length=20)]
Kind = Literal["smoke", "flash", "recon", "trap", "other"]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opponent: str = Field(min_length=1, max_length=150)
    seed: int = Field(default=1, strict=True, ge=0, le=2**32-1)
    site: Literal["A", "B", "C"]
    first: Literal["none", "attack", "defence"] = "none"
    routes: dict[Literal["5", "6", "7", "8", "9"], Route]
    casts: list[tuple[Time, Slot, Kind, Area]] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def check_routes(self):
        if len(self.routes) != 5:
            raise ValueError("Provide all five attackers")
        for route in self.routes.values():
            if route[0][0] or any(a[0] >= b[0] for a,b in zip(route, route[1:])):
                raise ValueError("Start at zero and increase waypoint times")
        return self

    def plan(self):
        return Plan({int(k): tuple(v) for k,v in self.routes.items()},
                    tuple(sorted(self.casts)), self.site, self.first)


@lru_cache(maxsize=1)
def index():
    return json.loads((ROOT/"index.json").read_text())


@app.get("/api/haven")
def haven():
    if not (ROOT/"index.json").is_file():
        raise HTTPException(503, "Build the Haven index with python -m sparring.webdata")
    return index()


@app.get("/api/scout/{team_id}")
def scout(team_id: int):
    if team_id not in range(len(haven()["teams"])):
        raise HTTPException(404, "Unknown team")
    return FileResponse(ROOT/f"{team_id}.json", headers={"Cache-Control": "private, no-store"})


@lru_cache(maxsize=1)
def engine():
    from .model import NetPolicy
    m, data = load()
    net, epoch = load_net(m)
    gate = json.loads((RUN/"gate2.json").read_text())
    if gate["epoch"] != epoch:
        raise RuntimeError("Gate 2 checkpoint mismatch")
    policy = NetPolicy(net.cpu(), data["reach"], gate["temperature"])
    pools = json.loads((ROOT/"setups.json").read_text())
    own = {name: [Setup(**s) for _,s in rows] for name,rows in pools.items()}
    return m, data["visibility"], policy, pools, own, sum(own.values(), [])


@lru_cache(maxsize=64)
def simulate(payload):
    req = Request.model_validate_json(payload)
    m, sees, policy, pools, teams, league = engine()
    own = teams.get(req.opponent, [])
    plan = req.plan()
    trials = many(plan, own, league, policy, m, sees, 200, req.seed, 30.)
    metrics = summary(trials, m, m.sites[plan.site])
    return dict(**metrics, own_setups=len(own), own_weight=len(own)/(len(own)+15),
                evidence=[rid for rid,_ in pools.get(req.opponent, [])],
                samples=[f for f,_ in trials[:12]], contacts=[c for _,c in trials[:12]])


@app.post("/run")
def run(request: Request):
    if request.opponent not in haven()["teams"]:
        raise HTTPException(404, "Unknown opponent")
    with lock:
        try:
            return simulate(json.dumps(request.model_dump(), sort_keys=True))
        except (FileNotFoundError, ImportError, RuntimeError) as exc:
            raise HTTPException(503, "Simulation unavailable. Check the model and Gate 2 files.") from exc


@app.get("/api/presets")
def presets():
    path = ROOT/"presets.json"
    if not path.exists():
        raise HTTPException(404, "Presets have not been built")
    return FileResponse(path, headers={"Cache-Control":"private, no-cache"})


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True))


if __name__ == "__main__":
    opponent = "G2 Esports"
    results = {name: run(Request(opponent=opponent, **plan)) for name,plan in haven()["plans"].items()}
    (ROOT/"presets.json").write_text(json.dumps(dict(opponent=opponent, plans=haven()["plans"],
                                                      results=results), allow_nan=False))
