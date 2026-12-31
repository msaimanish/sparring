import { createRoot } from "react-dom/client";
import { useState } from "react";
import {
  Radar,
  Route,
  Columns2,
  Database,
  ArrowRight,
  Shield,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "./style.css";
import { get, preload, type Info } from "./core";
import { Scout } from "./Scout";
import { Lab, Compare } from "./Lab";
const views = ["Scout", "Rehearse", "Compare"];
function App({ info }: { info: Info }) {
  const [view, go] = useState(0),
    [team, pick] = useState(
      info.teams["G2 Esports"] ? "G2 Esports" : Object.keys(info.teams)[0],
    ),
    [plan, change] = useState(info.plans.direct);
  const props = { info, team, plan };
  return (
    <>
      <div className="top">
        <nav>
          <div className="logo">
            <svg width="34" height="32" viewBox="0 0 34 32" fill="currentColor">
              <path d="M10 2H34L29 10H15L13 13H2ZM24 30H0L5 22H19L21 19H32ZM8 12H30L26 20H4Z" />
            </svg>
            SPARRING
          </div>
          <div className="tabs">
            {[Radar, Route, Columns2].map((Icon, i) => (
              <button
                key={i}
                aria-current={view === i ? "page" : undefined}
                onClick={() => go(i)}
              >
                <Icon />
                {views[i]}
              </button>
            ))}
          </div>
          <span className="source">
            <Database />
            GRID DATA
          </span>
        </nav>
      </div>
      <main>
        <div className="title">
          <div>
            <small>VALORANT &nbsp; / &nbsp; HAVEN</small>
            <h1>{views[view]}</h1>
          </div>
          <label className="team">
            <Shield />
            <select
              aria-label="Opponent"
              value={team}
              onChange={(e) => pick(e.target.value)}
            >
              {Object.keys(info.teams).map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          {view !== 1 && (
            <button className="primary" onClick={() => go(1)}>
              {view === 0 ? "Rehearse" : "Edit plan"}
              <ArrowRight />
            </button>
          )}
        </div>
        {view === 0 ? (
          <Scout key={team} {...props} />
        ) : view === 1 ? (
          <Lab key={team} {...props} change={change} compare={() => go(2)} />
        ) : (
          <Compare key={team} {...props} />
        )}
        <footer>
          Haven · Tactical schematic derived from GRID positions &nbsp; / &nbsp;
          2s intervals
        </footer>
      </main>
    </>
  );
}
const root = createRoot(document.getElementById("root")!);
root.render(<main>Loading Haven…</main>);
preload();
get<Info>("/api/haven")
  .then((info) => root.render(<App info={info} />))
  .catch(() =>
    root.render(
      <main>
        Haven data unavailable. Check the local API and index.{" "}
        <button onClick={() => location.reload()}>Retry</button>
      </main>,
    ),
  );
