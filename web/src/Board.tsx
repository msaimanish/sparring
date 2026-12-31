import React, { useRef } from "react";
import { Play, Pause, SkipBack, SkipForward } from "lucide-react";
import { clock, type Info, type Plan, type Point } from "./core";

const floor = (
  <g strokeLinejoin="round">
    <path
      fill="#202a35"
      stroke="#536371"
      strokeWidth=".45"
      d="M-1 34H10V31H16V23H29V17H42L46 11H60V16L71 20V25H80V29H87V36H97V35H109V56H105V85L96 91V98H85V104H66L63 107H49L44 101H34V87H26V84H11L2 77V58H-1Z"
    />
    <path
      fill="#10171f"
      stroke="#445465"
      strokeWidth=".45"
      fillRule="evenodd"
      d="M30 27L41 21L46 24H61L72 31V39H65V34H47V42H39V30H33ZM4 34H14V31H19V36H14V42H5ZM14 59H19V66H32V72H16V69H12ZM30 54H47V64H44V58H30ZM47 80H52V87H61V82H65V90L56 94H49L42 92ZM78 68H94V79H86V86H76V90H70V82H78ZM77 50H84V54H77ZM43 67H49V77H45V84H42V73H43Z"
    />
  </g>
);
const boxes = [
  [9, 48, 6, 4],
  [13, 42, 3, 4],
  [18, 54, 3, 3],
  [52, 46, 7, 4],
  [50, 53, 3, 2],
  [59, 52, 3, 3],
  [95, 48, 6, 6],
  [101, 43, 4, 2],
  [88, 49, 4, 3],
  [77, 59, 3, 4],
  [57, 76, 6, 3],
  [51, 69, 3, 3],
  [35, 84, 3, 4],
  [96, 80, 3, 4],
  [18, 75, 5, 3],
  [44, 18, 3, 3],
  [72, 32, 3, 4],
];
export function Board({
  info,
  heat = [],
  den = 1,
  players = [],
  plan,
  slot = 5,
  edit,
  aim = false,
}: {
  info: Info;
  heat?: Point[];
  den?: number;
  players?: (number | null)[];
  plan?: Plan;
  slot?: number;
  edit?: (a: number, t?: number) => void;
  aim?: boolean;
}) {
  const drag = useRef<number | undefined>(undefined);
  const points = info.points;
  function drop(e: React.PointerEvent<SVGSVGElement>) {
    if (!edit) return;
    const svg = e.currentTarget;
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      svg.getScreenCTM()!.inverse(),
    );
    const d = points.map(([x, y]) => Math.hypot(x - p.x, y - p.y));
    if (Math.min(...d) < 10)
      edit(d.indexOf(Math.min(...d)), aim ? undefined : drag.current);
    drag.current = undefined;
  }
  return (
    <svg
      className={"board " + (edit ? "edit" : "")}
      aria-label="Haven tactical schematic, attacker spawn at bottom"
      viewBox="-9 6 126 106"
      onPointerDown={(e) => {
        if (edit) e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerUp={drop}
      onPointerCancel={() => (drag.current = undefined)}
    >
      <defs>
        <radialGradient id="heat">
          <stop stopColor="#fffec1" />
          <stop offset=".16" stopColor="#ffd653" />
          <stop offset=".38" stopColor="#ffa02f" stopOpacity=".9" />
          <stop offset=".66" stopColor="#ff5f24" stopOpacity=".48" />
          <stop offset="1" stopColor="#ff5424" stopOpacity="0" />
        </radialGradient>
      </defs>
      {floor}
      {["#697887", "#354352"].map((stroke, i) => (
        <path
          key={i}
          stroke={stroke}
          fill="none"
          strokeLinecap="square"
          strokeWidth={i ? 6.9 : 7.5}
          d={info.edges
            .map(([a, b]) => "M" + points[a] + "L" + points[b])
            .join(" ")}
        />
      ))}
      {["A", "B", "C"].map((s, i) => (
        <rect
          key={s}
          x={[2, 47, 88][i]}
          y="40"
          width="19"
          height="17"
          rx=".7"
          strokeDasharray="1 .7"
          stroke="#a8c2c6"
          strokeWidth=".35"
          fill="#516475"
        />
      ))}
      {boxes.map(([x, y, w, h], i) => (
        <g key={i} strokeWidth=".28" stroke="#84919d">
          <rect x={x} y={y} width={w} height={h} fill="#202b36" />
          <path d={`M${x} ${y}l${w} ${h}m0 -${h}l-${w} ${h}`} opacity=".55" />
        </g>
      ))}
      {heat
        .slice()
        .reverse()
        .map(([a, n]) => (
          <circle
            key={a}
            cx={points[a][0]}
            cy={points[a][1]}
            r={4 + 10 * Math.sqrt(n / den)}
            fill="url(#heat)"
            opacity={Math.min(1, Math.sqrt(n / den) * 1.6)}
          >
            <title>
              {info.names[a]} · {n} / {den} rounds
            </title>
          </circle>
        ))}
      {info.names.map((n, i) => {
        const [x, y] = points[i],
          site = /^[ABC] Site$/.test(n);
        return site ||
          [
            "Defender Spawn",
            "Attacker Spawn",
            "A Long",
            "A Link",
            "Garage",
            "Mid Courtyard",
            "C Long",
            "C Link",
            "A Lobby",
            "C Lobby",
            "Sewer",
          ].includes(n) ? (
          <text
            key={i}
            x={x}
            y={y + (site ? -1 : 1)}
            className={site ? "site" : ""}
          >
            {site ? n[0] : n.toUpperCase()}
          </text>
        ) : null;
      })}
      {plan &&
        [
          ...Object.keys(plan.routes)
            .map(Number)
            .filter((k) => k !== slot),
          slot,
        ].map((k) => (
          <g key={k} opacity={k === slot ? 1 : 0.46}>
            <polyline
              fill="none"
              stroke={k === slot ? "#d0fc72" : "#78daff"}
              strokeWidth=".7"
              strokeDasharray="1.6 1"
              points={plan.routes[k].map(([, a]) => points[a]).join(" ")}
            />
            {k === slot &&
              plan.routes[k].map(([t, a]) => (
                <circle
                  key={t}
                  cx={points[a][0]}
                  cy={points[a][1]}
                  r="1.5"
                  fill="#caf773"
                  stroke="#151f27"
                  strokeWidth=".4"
                  onPointerDown={() => (drag.current = t)}
                >
                  <title>
                    {info.names[a]} · {t}s
                  </title>
                </circle>
              ))}
          </g>
        ))}
      {plan?.casts.map(([t, s, kind, a], i) => {
        const from = plan.routes[s].filter(([v]) => v <= t).at(-1)![1];
        return (
          <g key={i} stroke="#ffe294" strokeWidth=".45" fill="none">
            <path
              d={"M" + points[from] + "L" + points[a]}
              strokeDasharray="1 1"
            />
            <circle cx={points[a][0]} cy={points[a][1]} r="3">
              <title>
                {kind} · {t}s
              </title>
            </circle>
          </g>
        );
      })}
      {players.map((a, i) => {
        if (a == null || a < 0) return null;
        const [x, y] = points[a],
          same = players.filter((v) => v === a).length;
        return (
          <g
            key={i}
            transform={`translate(${x + (players.slice(0, i).filter((v) => v === a).length - (same - 1) / 2) * 4.2} ${y + 2})`}
          >
            <circle
              r="2.15"
              fill={i < 5 ? "#fe937d" : "#79ddff"}
              stroke="#101820"
              strokeWidth=".4"
            />
            <text y=".8" className="token">
              {(i % 5) + 1}
            </text>
            <title>
              {i < 5 ? "Defender" : "Attacker"} {(i % 5) + 1} · {info.names[a]}
            </title>
          </g>
        );
      })}
    </svg>
  );
}
export function Timeline({
  t,
  set,
  max = 30,
  marks = [],
}: {
  t: number;
  set: (t: number) => void;
  max?: number;
  marks?: [number, string][];
}) {
  const [play, toggle] = React.useState(false);
  React.useEffect(() => {
    if (!play) return;
    if (t >= max) {
      toggle(false);
      return;
    }
    const id = setTimeout(() => set(t + 2), 900);
    return () => clearTimeout(id);
  }, [play, t, max, set]);
  function move(v: number) {
    toggle(false);
    set(v);
  }
  return (
    <div className="timeline">
      <button
        aria-label="Previous frame"
        disabled={!t}
        onClick={() => move(t - 2)}
      >
        <SkipBack />
      </button>
      <button
        aria-label={play ? "Pause" : "Play"}
        disabled={!max}
        className="play"
        onClick={() => {
          if (t >= max) set(0);
          toggle(!play);
        }}
      >
        {play ? <Pause /> : <Play />}
      </button>
      <button
        aria-label="Next frame"
        disabled={t >= max}
        onClick={() => move(t + 2)}
      >
        <SkipForward />
      </button>
      <code>{clock(t)}</code>
      <div className="track">
        <input
          type="range"
          aria-label="Round time"
          min={0}
          step={2}
          max={max}
          value={t}
          onChange={(e) => move(+e.target.value)}
        />
        {marks.map(([v, label], i) => (
          <i
            key={i}
            style={{ left: (v / max) * 100 + "%" }}
            title={label + " · " + v + "s"}
          />
        ))}
      </div>
      <code>{clock(max)}</code>
    </div>
  );
}
