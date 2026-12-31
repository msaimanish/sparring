import test from "node:test";
import assert from "node:assert/strict";
import {
  density,
  tendencies,
  filterRows,
  hit,
  waypoint,
  type Row,
  type Info,
} from "../src/core.ts";
const r: Row = {
  side: 0,
  players: ["One", "Two", "Three", "Four", "Five", "Six"],
  frames: [
    [0, 0, 1, -1, -1, 1],
    [1, -1, -1, -1, -1, 0],
  ],
  operators: [5],
  utility: [
    [0, "trap", 0],
    [0, "trap", 0],
    [5, "flash", 1],
  ],
  id: "a",
  match: "b",
  date: "",
};
const info = { names: ["A", "B"], sites: { A: [0] } } as unknown as Info;
test("one count per round, excludes other side and stale samples", () => {
  assert.deepEqual(density([r], 0, ""), [
    [0, 1],
    [1, 1],
  ]);
  assert.deepEqual(density([r], 1, "One"), [[1, 1]]);
  assert.deepEqual(density([r], 2, ""), []);
  assert.deepEqual(
    tendencies([r], info, "", "").map(([k, v]) => [k, v.length]),
    [
      ["2+ players on A", 1],
      ["trap · A", 1],
    ],
  );
});
test("player and utility must match the same slot", () => {
  assert.equal(filterRows([r], 0, "Two", "trap").length, 0);
  assert.equal(filterRows([r], 0, "One", "trap").length, 1);
  assert.equal(filterRows([r], 0, "", "flash").length, 0);
});
test("waypoints replace, sort and preserve presets", () => {
  const plan = {
    site: "A",
    routes: {
      5: [
        [0, 1],
        [8, 0],
      ] as [number, number][],
    },
    casts: [],
    first: "none",
  };
  const changed = waypoint(waypoint(plan, 5, 8, 1), 5, 4, 0);
  assert.equal(hit(changed, info), 4);
  assert.equal(hit(plan, info), 8);
  assert.equal(changed.routes[5].length, 3);
});
