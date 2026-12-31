import { useState, useEffect } from "react";
import {
  Route,
  ChartNoAxesCombined,
  Play,
  Trash2,
  ArrowRight,
  RotateCcw,
} from "lucide-react";
import { Board, Timeline } from "./Board";
import {
  clock,
  pct,
  presets,
  simulate,
  hit,
  ticks,
  waypoint,
  type Info,
  type Plan,
  type Result,
} from "./core";
type Props = { team: string; info: Info; plan: Plan };
function useRun({ team, plan }: Props, active: boolean) {
  const [state, update] = useState<{
      plan?: Plan;
      data?: Result;
      error?: boolean;
    }>({}),
    [id, retry] = useState(0);
  useEffect(() => {
    let ok = true;
    update({});
    if (active)
      simulate(team, plan)
        .then((data) => {
          if (ok) update({ plan, data });
        })
        .catch(() => {
          if (ok) update({ plan, error: true });
        });
    return () => {
      ok = false;
    };
  }, [team, plan, id, active]);
  return {
    ...(active && state.plan === plan ? state : {}),
    retry: () => retry(id + 1),
  };
}
function Results({
  result: r,
  plan,
  info,
}: {
  result: Result;
  plan: Plan;
  info: Info;
}) {
  const [k, choose] = useState(2);
  const entry = hit(plan, info);
  return (
    <section>
      <header>
        <ChartNoAxesCombined />
        <b>Simulated</b>
        <span className="badge sim">{r.runs} runs</span>
        {r.cached && <small>Saved preset</small>}
      </header>
      <div className="pad">
        <strong>
          {r.hits === 0
            ? "No site entry. Adjust the route."
            : r.hits < r.runs
              ? `Reached ${plan.site} in ${r.hits} of ${r.runs} runs.`
              : `Fewer than two defenders on ${plan.site} at entry in ${pct(1 - r.within[2][0])} of runs.`}
        </strong>
        <p>
          {r.own_setups} team openings · {pct(r.own_weight)} team weight.
          Remaining setups come from the league.
        </p>
        {r.hits > 0 && (
          <>
            <div className="seg">
              {[2, 3].map((v) => (
                <button
                  key={v}
                  aria-pressed={k === v}
                  onClick={() => choose(v)}
                >
                  {v === 2 ? "Second" : "Third"} defender
                </button>
              ))}
            </div>
            <p>Present by time after entry · all {r.runs} runs</p>
            {Object.entries(r.within[k])
              .filter(([x]) => entry + Number(x) <= 30)
              .map(([x, v]) => (
                <div key={x} className="metric">
                  <small>{x === "0" ? "Entry" : "+" + x + "s"}</small>
                  <div className="bar">
                    <i style={{ width: v * 100 + "%" }} />
                  </div>
                  <code>{pct(v)}</code>
                </div>
              ))}
            <h4>Empty at entry · {r.hits} hits</h4>
            {info.sites[plan.site].map((a) => (
              <div className="line" key={a}>
                {info.names[a]}
                <code>{pct(r.empty[a]!)}</code>
              </div>
            ))}
          </>
        )}
      </div>
    </section>
  );
}
function Retry({ retry }: { retry: () => void }) {
  return (
    <div role="alert" className="pad">
      Simulation unavailable. Check the API.{" "}
      <button onClick={retry}>Retry</button>
    </div>
  );
}
export function Lab(
  props: Props & { change: (p: Plan) => void; compare: () => void },
) {
  const { plan, info, change } = props;
  const [t, set] = useState(0),
    [slot, choose] = useState(5),
    [a, area] = useState(0),
    [kind, mode] = useState(""),
    [sample, pick] = useState(0),
    [active, run] = useState(false);
  const { data, error, retry } = useRun(props, active);
  function edit(p: Plan) {
    run(false);
    pick(0);
    change(p);
  }
  function place(target: number, time = t) {
    if (kind) {
      if (plan.casts.length < 20)
        edit({ ...plan, casts: [...plan.casts, [t, slot, kind, target]] });
    } else edit(waypoint(plan, slot, time, target));
    area(target);
  }
  const entry = hit(plan, info),
    contact = data?.contacts[sample];
  const marks: [number, string][] = plan.casts.map(([v, , k]) => [v, k]);
  if (isFinite(entry)) marks.push([entry, "Planned hit"]);
  if (contact) marks.push([contact[0], "Contact"]);
  const frame = data?.samples[sample][t / 2];
  const players = frame
    ? [...frame[1], ...[5, 6, 7, 8, 9].map((s) => frame[2][s] ?? null)]
    : [
        ...Array(5).fill(null),
        ...Object.values(plan.routes).map(
          (r) => r.filter(([v]) => v <= t).at(-1)![1],
        ),
      ];
  return (
    <>
      <div className="filters">
        {Object.entries(presets).map(([k, n]) => (
          <button
            key={k}
            aria-pressed={plan === info.plans[k]}
            onClick={() => {
              edit(info.plans[k]);
              set(0);
            }}
          >
            {n}
          </button>
        ))}
        <button
          className="primary push"
          disabled={active && !data && !error}
          onClick={() => (active ? retry() : run(true))}
        >
          <Play />
          {active && !data && !error ? "Simulating…" : "Run 200"}
        </button>
      </div>
      <div className="grid">
        <section>
          <header>
            <Route />
            <b>Haven</b>
            <span className="badge sim">{data ? "Simulated" : "Plan"}</span>
            {data && (
              <select
                aria-label="Sample run"
                className="push"
                value={sample}
                onChange={(e) => pick(+e.target.value)}
              >
                {data.samples.map((_, i) => (
                  <option key={i} value={i}>
                    Run {i + 1} / 12
                  </option>
                ))}
              </select>
            )}
          </header>
          <div className="field">
            <Board
              info={info}
              players={players}
              plan={plan}
              slot={slot}
              aim={!!kind}
              edit={place}
            />
            <small className="legend">
              <span className="blue">● Attack</span>
              {data && <span className="red">● Defence</span>}
            </small>
          </div>
          <Timeline t={t} set={set} marks={marks} />
          <div className="row">
            {marks.map(([v, n], i) => (
              <button key={i} onClick={() => set(v)}>
                {n} · {clock(v)}
              </button>
            ))}
          </div>
        </section>
        <aside>
          {error && <Retry retry={retry} />}
          {data && (
            <>
              <Results result={data} info={info} plan={plan} />
              <button className="primary" onClick={props.compare}>
                Compare against preset <ArrowRight />
              </button>
            </>
          )}
          <section>
            <header>
              <b>Plan editor</b>
              <button
                className="push"
                onClick={() => {
                  edit(info.plans.direct);
                  set(0);
                  mode("");
                }}
              >
                <RotateCcw />
                Reset
              </button>
            </header>
            <div className="pad">
              <div className="line">
                Target
                <select
                  aria-label="Site"
                  value={plan.site}
                  onChange={(e) => edit({ ...plan, site: e.target.value })}
                >
                  {["A", "B", "C"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div className="line">
                First contact
                <select
                  aria-label="First contact"
                  value={plan.first}
                  onChange={(e) => edit({ ...plan, first: e.target.value })}
                >
                  <option value="none">No kill</option>
                  <option value="attack">Attack wins</option>
                  <option value="defence">Defence wins</option>
                </select>
              </div>
              <h4>Attacker</h4>
              <div className="seg">
                {[5, 6, 7, 8, 9].map((s) => (
                  <button
                    key={s}
                    aria-pressed={s === slot}
                    onClick={() => choose(s)}
                  >
                    A{s - 4}
                  </button>
                ))}
              </div>
              <p>
                Choose a time and area, then Set or Cast. Select an existing
                route time to replace it. On the map, drag a waypoint to move it
                or aim utility at a target.
              </p>
              <div className="line">
                <select
                  aria-label="Tool"
                  value={kind}
                  onChange={(e) => mode(e.target.value)}
                >
                  <option value="">Waypoint</option>
                  {["flash", "smoke", "trap", "recon", "other"].map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
                <select
                  aria-label="Time"
                  value={t}
                  onChange={(e) => set(+e.target.value)}
                >
                  {ticks.map((v) => (
                    <option key={v} value={v}>
                      {clock(v)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="line">
                <select
                  aria-label="Area"
                  value={a}
                  onChange={(e) => area(+e.target.value)}
                >
                  {info.names.map((n, i) => (
                    <option key={i} value={i}>
                      {n}
                    </option>
                  ))}
                </select>
                <button
                  disabled={!!kind && plan.casts.length >= 20}
                  onClick={() => place(a)}
                >
                  {kind ? "Cast" : "Set"}
                </button>
              </div>
              <h4>A{slot - 4} route</h4>
              {plan.routes[slot].map(([v, b]) => (
                <div key={v} className="line">
                  <button
                    onClick={() => {
                      set(v);
                      area(b);
                      mode("");
                    }}
                  >
                    {clock(v)} · {info.names[b]}
                  </button>
                  {v > 0 && (
                    <button
                      aria-label={"Remove waypoint " + v}
                      onClick={() =>
                        edit({
                          ...plan,
                          routes: {
                            ...plan.routes,
                            [slot]: plan.routes[slot].filter(([x]) => x !== v),
                          },
                        })
                      }
                    >
                      <Trash2 />
                    </button>
                  )}
                </div>
              ))}
              <h4>Utility · {plan.casts.length} / 20</h4>
              {plan.casts.map(([v, s, k, b], i) => (
                <div className="line" key={i}>
                  {v}s · A{s - 4} {k} → {info.names[b]}
                  <button
                    aria-label={"Remove cast " + (i + 1)}
                    onClick={() =>
                      edit({
                        ...plan,
                        casts: plan.casts.filter((_, j) => i !== j),
                      })
                    }
                  >
                    <Trash2 />
                  </button>
                </div>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}
function Variant({
  info,
  plan,
  result,
}: Props & { result: ReturnType<typeof useRun> }) {
  const { data, error, retry } = result;
  return data ? (
    <Results result={data} plan={plan} info={info} />
  ) : error ? (
    <Retry retry={retry} />
  ) : (
    <p role="status">Simulating 200 runs…</p>
  );
}
export function Compare({ team, info, plan }: Props) {
  const [keys, update] = useState([
    "direct",
    plan === info.plans.direct ? "flash" : "draft",
  ]);
  const options = { ...presets, draft: "Current plan" };
  const plans = keys.map((k) => (k === "draft" ? plan : info.plans[k]));
  const results = [
    useRun({ team, info, plan: plans[0] }, true),
    useRun({ team, info, plan: plans[1] }, true),
  ];
  const [left, right] = results.map((r) => r.data);
  const delta =
    left && right ? (right.within[2][0] - left.within[2][0]) * 100 : 0;
  return (
    <>
      <p>
        Matched openings · seed 1 · 200 simulations per plan. Arrival rates
        describe defensive presence, not round wins.
      </p>
      {left && right && left.hits === 200 && right.hits === 200 && (
        <section className="pad comparison" role="status">
          <b>Two or more defenders at entry</b>
          <code>
            {pct(left.within[2][0])} → {pct(right.within[2][0])}
          </code>
          <span>
            {delta > 0 ? "+" : ""}
            {delta.toFixed(1)} pp
          </span>
        </section>
      )}
      <div className="compare">
        {keys.map((key, i) => {
          const p = key === "draft" ? plan : info.plans[key];
          return (
            <aside key={i}>
              <div className="line">
                <select
                  aria-label={"Plan " + (i + 1)}
                  value={key}
                  onChange={(e) =>
                    update(keys.map((v, j) => (j === i ? e.target.value : v)))
                  }
                >
                  {Object.entries(options).map(([k, n]) => (
                    <option key={k} value={k}>
                      {n}
                    </option>
                  ))}
                </select>
                <small>
                  Site {p.site} · {p.casts.length} casts
                </small>
              </div>
              <Variant
                result={results[i]}
                key={key}
                team={team}
                info={info}
                plan={p}
              />
            </aside>
          );
        })}
      </div>
    </>
  );
}
