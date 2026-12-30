// Every lab is first answered wrongly and then solved as a learner would: a
// check has to refuse a wrong answer and accept a right one.
import { expect, test } from "@playwright/test";

const LABS = ["weave", "losses", "keys", "moment"];

test.beforeEach(async ({ page, baseURL }) => {
  page.on("pageerror", (e) => { throw e; });
  // Nothing may come from another host.
  await page.route((url) => url.origin !== new URL(baseURL).origin, (route) => { throw new Error(`the page asks ${route.request().url()}`); });
});

async function open(page, lab) {
  await page.goto(`/labs/${lab}.html`);
  await expect(page.locator("body")).toHaveAttribute("data-ready", "true");
}

async function press(page, name) {
  await page.getByRole("button", { name, exact: true }).click();
  await expect(page.locator("#check")).toBeEnabled();
}

async function check(page, verdict) {
  await press(page, "Check my work");
  await expect(page.locator("#verdict")).toHaveText(verdict);
}

async function edit(page, from, to) {
  const editor = page.locator("#manifest");
  const text = await editor.inputValue();
  expect(text).toContain(from);
  await editor.fill(text.replace(from, to));
}

const says = (page, text) => expect(page.locator("#says")).toContainText(text);
const shows = (page, text) => expect(page.locator("#state")).toContainText(text);

test("a cluster in a score", async ({ page }) => {
  await open(page, "weave");
  await check(page, /Try to restore before/);
  await edit(page, "borscht", "solyanka");
  await press(page, "Compose a night");
  await shows(page, "The first loudnesses in it");
  await press(page, "Restore");
  await says(page, "Not yet: no snapshot is complete yet");
  await check(page, "The backup is not whole yet. Compose further.");
  await press(page, "Compose five nights");
  await press(page, "Compose five nights");
  await press(page, "Compose five nights");
  await check(page, "The backup is whole. Restore it.");
  await press(page, "Restore");
  await shows(page, "solyanka");
  await check(page, "Done.");
  await page.goto("/labs/");
  await expect(page.locator("li", { hasText: "A cluster in a score" })).toContainText("Done.");
});

test("a manifest that cannot be a cluster is refused", async ({ page }) => {
  await open(page, "weave");
  await page.locator("#manifest").fill("kind: [");
  await press(page, "Compose a night");
  await says(page, "Refused: the manifest is not YAML");
  await page.locator("#manifest").fill("{apiVersion: v1, kind: Secret, metadata: {name: a, namespace: b}}");
  await press(page, "Compose a night");
  await says(page, "Refused: an atelier does not read Secrets");
  await press(page, "Reset");
  await expect(page.locator("#manifest")).toHaveValue(/borscht/);
});

test("burnt scores", async ({ page }) => {
  await open(page, "losses");
  const boxes = page.locator("#state input");
  const all = await boxes.count();
  await check(page, /^Lose at least half/);
  // Too much: one score is not enough.
  for (let i = 1; i < all; i++) await boxes.nth(i).check();
  await press(page, "Burn the chosen");
  await press(page, "Restore");
  await says(page, "It did not come back");
  await press(page, "Reset");
  await expect(boxes).toHaveCount(all);
  // More than half of the frames, and one of the scores that are left is changed.
  for (let i = 0; i < 5; i++) await boxes.nth(i).check();
  await press(page, "Burn the chosen");
  await boxes.last().check();
  await press(page, "Change a loudness");
  await press(page, "Restore");
  await shows(page, "Not accepted by the decoder");
  await shows(page, "borscht");
  await check(page, "Done.");
});

test("who holds the keys", async ({ page }) => {
  await open(page, "keys");
  const cluster = (name) => page.getByRole("group", { name: "In the cluster" }).getByLabel(name, { exact: true });
  const kept = (name) => page.getByRole("group", { name: "With you, offline" }).getByLabel(name, { exact: true });
  await press(page, "Let it happen");
  await shows(page, "The thief read the whole cluster with owner.key.");
  await check(page, "The thief reads your cluster.");
  await cluster("owner.key").uncheck();
  await kept("atelier.key").check();
  await press(page, "Let it happen");
  await shows(page, "The thief could not read it: with atelier.key");
  await check(page, /lost for good/);
  await cluster("atelier.key").uncheck();
  await press(page, "Let it happen");
  await says(page, "the atelier does not start");
  await cluster("atelier.key").check();
  await kept("owner.key").check();
  await press(page, "Let it happen");
  await shows(page, "You read the whole cluster with owner.key.");
  await check(page, "Done.");
});

test("the day before the mistake", async ({ page }) => {
  await open(page, "moment");
  await check(page, /Make the mistake first/);
  await edit(page, '"7"', '"700"');
  await press(page, "Live six nights");
  await press(page, "Live six nights");
  await press(page, "Live six nights");
  await press(page, "Restore");
  await shows(page, "700");
  await check(page, /with the mistake in it/);
  await page.locator("#at").fill("2027-01-05");
  await press(page, "Restore");
  await shows(page, "What came back, of 2027-01-01");
  await check(page, "Done.");
});

test("the pages work on a narrow screen and name their parts", async ({ page }) => {
  for (const path of ["/", "/labs/", ...LABS.map((l) => `/labs/${l}.html`), "/handbook/", "/handbook/install.html"]) {
    await page.goto(path);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), path).toBe(true);
    await expect(page.locator("h1")).toHaveCount(1);
  }
});
