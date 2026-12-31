import { useState, useMemo, useEffect } from "react";
import {
  ChevronRight,
  Layers,
  MapPinned,
  Radio,
  Users,
  ScanEye,
} from "lucide-react";
import { Board, Timeline } from "./Board";
import {
  density,
  filterRows,
  tendencies,
  get,
  pct,
  type Info,
  type Row,
} from "./core";

export function Scout({ info, team }: { info: Info; team: string }) {
  const [offset, page] = useState(0);
  const [rows, load] = useState<Row[]>(),
    [error, fail] = useState(false);
  useEffect(() => {
    get<Row[]>("/api/scout/" + info.teams[team].id)
      .then(load)
      .catch(() => fail(true));
  }, [team, info]);
  const [side, choose] = useState(0),
    [player, pick] = useState(""),
    [ability, cast] = useState(""),
    [t, set] = useState(0),
    [key, select] = useState(""),
    [index, jump] = useState(0);
  const all = useMemo(
    () => rows?.filter((r) => r.side === side) ?? [],
    [rows, side],
  );
  const players = useMemo(
    () =>
      Array.from(
        new Set(all.flatMap((r) => r.players.slice(side, side + 5))),
      ).sort(),
    [all, side],
  );
  const abilities = useMemo(
    () =>
      Array.from(
        new Set(
          all.flatMap((r) =>
            r.utility
              .filter(
                ([s]) =>
                  s >= side &&
                  s < side + 5 &&
                  (!player || r.players[s] === player),
              )
              .map((c) => c[1]),
          ),
        ),
      ).sort(),
    [all, side, player],
  );
  const filtered = useMemo(
    () => filterRows(all, side, player, ability),
    [all, side, player, ability],
  );
  const stats = useMemo(
    () => tendencies(filtered, info, player, ability),
    [filtered, info, player, ability],
  );
  const group = stats.find(([k]) => k === key)?.[1] ?? filtered;
  const row = key ? group[index] : undefined;
  const heat = density(filtered, t / 2, player);
  const n = filtered.length;
  function reset(k = "") {
    if (!k) page(0);
    jump(0);
    select(k);
    set(0);
  }
  if (!rows)
    return (
      <p role="status">
        {error
          ? "Could not load rounds. Restart the local API and refresh."
          : "Loading observed rounds…"}
      </p>
    );
  return (
    <>
      <div className="filters">
        <div className="seg">
          {["Defence", "Attack"].map((s, i) => (
            <button
              key={s}
              aria-pressed={side === i * 5}
              onClick={() => {
                choose(i * 5);
                pick("");
                cast("");
                reset();
              }}
            >
              {s}
            </button>
          ))}
        </div>
        <select
          aria-label="Player"
          value={player}
          onChange={(e) => {
            pick(e.target.value);
            cast("");
            reset();
          }}
        >
          <option value="">All players</option>
          {players.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <select
          aria-label="Pre-round ability"
          value={ability}
          onChange={(e) => {
            cast(e.target.value);
            reset();
          }}
        >
          <option value="">All abilities</option>
          {abilities.map((a) => (
            <option key={a}>{a}</option>
          ))}
        </select>
        <span className="muted push">
          {n} rounds · {new Set(filtered.map((r) => r.match)).size} series
        </span>
      </div>
      {!n ? (
        <p>No matching rounds. Try the other side or clear filters.</p>
      ) : (
        <div className="grid">
          <section>
            <header>
              <MapPinned />
              <b>Haven</b>
              <span className="badge">Observed</span>
              <div className="seg push">
                <button aria-pressed={!row} onClick={() => reset()}>
                  <Layers />
                  Heatmap
                </button>
                <button
                  aria-pressed={!!row}
                  onClick={() => reset("All rounds")}
                >
                  <ScanEye />
                  Replay
                </button>
              </div>
            </header>
            <div className="field">
              <Board
                info={info}
                heat={row ? [] : heat}
                den={n}
                players={row?.frames[t / 2]}
              />
              <small className="corner">
                {row ? "Round " + row.id.split("-").pop() : "Area occupancy"}
              </small>
              {row ? (
                <small className="legend">
                  <span className="red">● Defence</span>{" "}
                  <span className="blue">● Attack</span>
                </small>
              ) : (
                <small className="legend">
                  Low <i className="gradient" /> High
                </small>
              )}
            </div>
            {row && (
              <div className="row">
                <span>{key}</span>
                <select
                  aria-label="Observed round"
                  value={index}
                  onChange={(e) => {
                    jump(+e.target.value);
                    set(0);
                  }}
                >
                  {group.map((r, i) => (
                    <option key={r.id} value={i}>
                      {i + 1} / {group.length} · {r.date} · R
                      {r.id.split("-").pop()}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <Timeline
              key={key + index + side + player + ability}
              t={t}
              set={set}
              max={row ? (row.frames.length - 1) * 2 : 30}
            />
          </section>
          <aside>
            <section>
              <header>
                <Radio />
                <b>Top positions</b>
                <code className="push">{t}s</code>
              </header>
              <div className="pad">
                {heat.slice(0, 3).map(([a, v]) => (
                  <div key={a} className="stat">
                    <div>
                      <b>{info.names[a]}</b>
                      <small>
                        {v} / {n}
                      </small>
                      <code>{pct(v / n)}</code>
                    </div>
                    <div className="bar">
                      <i style={{ width: (v / n) * 100 + "%" }} />
                    </div>
                  </div>
                ))}
                {!heat.length && <p>No fresh positions at this time.</p>}
                <p>
                  Rounds with a player in each area. Positions expire after 4
                  seconds.
                </p>
              </div>
            </section>
            <section>
              <header>
                <Users />
                <b>Opening tendencies</b>
                {stats.length > 5 && (
                  <div className="seg push">
                    <button
                      disabled={!offset}
                      aria-label="Previous tendencies"
                      onClick={() => page(offset - 5)}
                    >
                      ‹
                    </button>
                    <small>
                      {offset / 5 + 1}/{Math.ceil(stats.length / 5)}
                    </small>
                    <button
                      disabled={offset + 5 >= stats.length}
                      aria-label="Next tendencies"
                      onClick={() => page(offset + 5)}
                    >
                      ›
                    </button>
                  </div>
                )}
              </header>
              <div className="list">
                {stats.slice(offset, offset + 5).map(([k, rs]) => (
                  <button
                    key={k}
                    aria-pressed={key === k}
                    onClick={() => reset(k)}
                  >
                    <span>{k}</span>
                    <small>
                      {rs.length} / {n}
                    </small>
                    <ChevronRight />
                  </button>
                ))}
              </div>
              <p className="note">
                Select a row to replay matching rounds. Utility shows the
                pre-round caster’s area.
              </p>
            </section>
          </aside>
        </div>
      )}
    </>
  );
}
