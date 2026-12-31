export type Point = [number, number];
export type Cast = [number, number, string, number];
export type Plan = {
  site: string;
  first: string;
  routes: Record<number, Point[]>;
  casts: Cast[];
};
export type Info = {
  names: string[];
  sites: Record<string, number[]>;
  plans: Record<string, Plan>;
  points: Point[];
  edges: Point[];
  teams: Record<string, { id: number; setups: number }>;
};
export type Row = {
  id: string;
  match: string;
  date: string;
  side: number;
  frames: number[][];
  players: string[];
  operators: number[];
  utility: [number, string, number][];
};
export type Result = {
  runs: number;
  hits: number;
  within: Record<number, Record<number, number>>;
  empty: (number | null)[];
  own_setups: number;
  own_weight: number;
  samples: [number, (number | null)[], Record<number, number>][][];
  contacts: ([number, number, number, number] | null)[];
  cached?: boolean;
};
export const presets: Record<string, string> = {
  direct: "Direct A",
  route: "A + mid pressure",
  flash: "A + B flash",
};
export const ticks = Array.from({ length: 16 }, (_, i) => i * 2);
export const pct = (n: number) => Number((n * 100).toFixed(1)) + "%";
export const clock = (t: number) => "0:" + String(t).padStart(2, "0");
export function waypoint(plan: Plan, slot: number, t: number, a: number) {
  const path = plan.routes[slot].filter(([time]) => time !== t);
  const point: Point = [t, a];
  return {
    ...plan,
    routes: {
      ...plan.routes,
      [slot]: [...path, point].sort((x, y) => x[0] - y[0]),
    },
  };
}
export function filterRows(
  rows: Row[],
  side: number,
  player: string,
  ability: string,
) {
  return rows.filter(
    (r) =>
      r.side === side &&
      r.players.some(
        (p, s) =>
          s >= side &&
          s < side + 5 &&
          (!player || p === player) &&
          (!ability ||
            r.utility.some(([slot, name]) => slot === s && name === ability)),
      ),
  );
}
export function tendencies(
  rows: Row[],
  info: Info,
  player: string,
  ability: string,
) {
  const counts = new Map<string, Row[]>();
  for (const r of rows) {
    const matches = (slot: number) =>
      slot >= r.side &&
      slot < r.side + 5 &&
      (!player || r.players[slot] === player);
    const keys = new Set<string>();
    if (!ability) {
      if (r.operators.some(matches)) keys.add("Operator equipped");
      for (const [site, areas] of Object.entries(info.sites)) {
        const n = r.frames[0].filter(
          (a, i) => matches(i) && areas.includes(a),
        ).length;
        if (n >= (player ? 1 : 2))
          keys.add(player ? "Starts on " + site : "2+ players on " + site);
      }
    }
    for (const [s, name, a] of r.utility)
      if (matches(s) && (!ability || ability === name))
        keys.add(
          name.replaceAll("-", " ") +
            " · " +
            (info.names[a] ?? "Unknown origin"),
        );
    for (const k of keys) {
      if (!counts.has(k)) counts.set(k, []);
      counts.get(k)!.push(r);
    }
  }
  return [...counts].sort((a, b) => b[1].length - a[1].length);
}
export function density(rows: Row[], frame: number, player: string) {
  const counts = new Map<number, number>();
  for (const r of rows) {
    const areas = new Set(
      r.frames[frame]?.filter(
        (a, s) =>
          a >= 0 &&
          s >= r.side &&
          s < r.side + 5 &&
          (!player || r.players[s] === player),
      ),
    );
    for (const a of areas) counts.set(a, (counts.get(a) || 0) + 1);
  }
  return [...counts].sort((a, b) => b[1] - a[1]);
}
export function hit(plan: Plan, info: Info) {
  return Math.min(
    ...Object.values(plan.routes)
      .flat()
      .filter(([, a]) => info.sites[plan.site].includes(a))
      .map(([t]) => t),
  );
}
export async function get<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    signal: AbortSignal.timeout(5000),
    ...options,
  });
  if (!res.ok) throw Error("Request failed (" + res.status + ")");
  return res.json();
}
type Library = {
  opponent: string;
  plans: Record<string, Plan>;
  results: Record<string, Result>;
};
let backup: Promise<Library | undefined>;
export function preload() {
  backup = get<Library>("/api/presets").catch(() => undefined);
}
export async function simulate(opponent: string, plan: Plan) {
  try {
    return await get<Result>("/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ opponent, ...plan, seed: 1 }),
    });
  } catch (e) {
    const lib = await backup;
    const key =
      lib &&
      Object.keys(lib.plans).find(
        (k) => JSON.stringify(lib.plans[k]) === JSON.stringify(plan),
      );
    if (lib && key && lib.opponent === opponent)
      return { ...lib.results[key], cached: true };
    throw e;
  }
}
