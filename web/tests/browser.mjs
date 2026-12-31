// Run against the private production build on loopback. No recordings or exports.
import assert from "node:assert/strict";
import { chromium } from "playwright";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:8000");
  const button = (name) =>
    page.getByRole("button", { name, exact: true }).first();
  const press = (k) => page.keyboard.press(k);
  async function reach(locator, reverse = false) {
    await locator.waitFor();
    for (let i = 0; i < 100; i++) {
      if (await locator.evaluate((n) => n === document.activeElement)) return;
      await press(reverse ? "Shift+Tab" : "Tab");
    }
    throw Error("Cannot tab to " + locator);
  }
  async function activate(name, reverse = false) {
    await reach(button(name), reverse);
    await press("Enter");
  }
  await page.getByText("Top positions").waitFor();
  await reach(page.getByLabel("Round time"));
  await press("ArrowRight");
  assert.equal(await page.getByLabel("Round time").inputValue(), "2");
  await activate("Rehearse", true);
  await activate("0:04 · A Garden");
  await reach(page.getByLabel("Area", { exact: true }), true);
  await page.keyboard.type("A Site");
  assert.equal(
    await page.getByLabel("Area", { exact: true }).inputValue(),
    "0",
  );
  await activate("Set");
  await button("0:04 · A Site").waitFor();
  await reach(page.getByLabel("Tool"), true);
  await page.keyboard.type("flash");
  await activate("Cast");
  await activate("Remove cast 3");
  assert.equal(await button("Remove cast 3").count(), 0);
  await activate("Remove waypoint 4", true);
  assert.equal(await button("0:04 · A Site").count(), 0);
  await activate("Run 200", true);
  await page.getByText("200 runs", { exact: true }).waitFor();
  await activate("Compare", true);
  await page.getByText("200 runs", { exact: true }).nth(1).waitFor();
  await page.locator(".comparison").waitFor();
  await page.route("**/run", (route) => route.abort());
  await button("Rehearse").click();
  await button("Direct A").click();
  await button("Run 200").click();
  await page.getByText("Saved preset").waitFor();
  await page.getByLabel("Site", { exact: true }).selectOption("B");
  await button("Run 200").click();
  await page.getByRole("alert").waitFor();
  assert.equal(await page.getByText("Saved preset").count(), 0);
  await page.setViewportSize({ width: 375, height: 810 });
  for (const name of ["Rehearse", "Compare", "Scout"]) {
    await button(name).click();
    await page.getByRole("heading", { name, exact: true }).waitFor();
    if (name === "Scout") await page.getByText("Top positions").waitFor();
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      375,
    );
  }
  await button("Next tendencies").click();
  await page.locator(".list button").first().click();
  await page.getByLabel("Observed round").waitFor();
  assert.equal(await page.getByText("Simulated", { exact: true }).count(), 0);
  assert.deepEqual(errors, []);
  console.log(
    "Passed keyboard scrubbing, waypoint editing, utility, live simulation and comparison",
  );
} finally {
  await browser.close();
}
