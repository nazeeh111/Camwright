// Installed wheel, real loopback server and packaged examples. No fixture API.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const { chromium } = require("playwright-core");
const axe = require("axe-core");

async function verifyLayout(page, width, state) {
  await page.screenshot({ path: `work/screens/${width}-${state}.png`, fullPage: true });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
  assert.equal(await page.locator("#check").evaluate(el => getComputedStyle(el).transitionDuration), "0s");
  const violations = await page.evaluate(async () => {
    const result = await window.axe.run({ runOnly: {
      type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"],
    } });
    return result.violations.map(v => [v.id, v.nodes.map(n => n.target)]);
  });
  assert.deepEqual(violations, []);
}

async function verifyArchive(page, control, name) {
  const [download] = await Promise.all([
    page.waitForEvent("download", { timeout: 35000 }), page.locator(control).press("Enter"),
  ]);
  assert.equal(download.suggestedFilename(), `camwright-${name}.zip`);
  execFileSync("python", ["-c", `
import json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    if sys.argv[2] == 'inspection':
        assert set(z.namelist()) == {'inspection.html', 'inspection.json'}
        record = json.loads(z.read('inspection.json'))
        assert record['result']['status'] == 'fail'
        assert record['project']['base_radius'] == '20'
        assert record['pressure_guide']['trial_base_mm'] == '22.021'
    else:
        assert json.loads(z.read('camwright-project.json'))['base_radius'] == '22.021'
        assert json.loads(z.read('checks.json'))['status'] == 'pass'
        assert json.loads(z.read('export.json'))['dxf']['status'] == 'pass'
        assert {'cam.dxf', 'pitch.dxf'} <= set(z.namelist())
`, await download.path(), name]);
}

async function inspect(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 920 }, reducedMotion: "reduce" });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const first = await page.goto("http://127.0.0.1:4477/");
  assert.equal(first.status(), 200);
  assert.equal(await first.text(), fs.readFileSync("camwright/static/index.html", "utf8"));
  await page.locator("#overall.pass").waitFor();
  await page.evaluate(axe.source);
  await page.locator("#base").fill("20");
  assert.equal(await page.locator("#export").isEnabled(), false);
  await page.locator("#check").press("Enter");
  await page.locator("#overall.fail").waitFor();
  await page.locator("#profile-witness").press("Enter");
  await page.locator("#cursor:focus").waitFor();
  assert.equal(await page.locator("#cursor").inputValue(), "60");
  await page.locator("#cursor").press("ArrowRight");
  assert.equal(await page.locator("#cursor").inputValue(), "61");
  assert.equal(await page.locator("#pitch-limit").textContent(), "27.020010569 to 27.02001057 mm");
  assert.equal(await page.locator("#export").isEnabled(), false);
  await verifyLayout(page, width, "failed");
  if (width === 1440) await verifyArchive(page, "#inspection", "inspection");

  await page.getByRole("button", { name: "Try 22.021 mm base" }).press("Enter");
  await page.locator("#check:focus").waitFor();
  assert.equal(await page.locator("#base").inputValue(), "22.021");
  assert.equal(await page.locator("#roller").inputValue(), "5");
  for (const key of ["inspection", "export"]) assert.equal(await page.locator("#" + key).isEnabled(), false);
  await page.keyboard.press("Enter");
  await page.locator("#overall.pass").waitFor();
  assert.equal(await page.locator("#try-base").isVisible(), false);
  assert.equal(await page.locator("#export").isEnabled(), true);
  await verifyLayout(page, width, "trial");
  if (width === 1440) await verifyArchive(page, "#export", "profile");
  await page.locator("#undo").press("Enter");
  assert.equal(await page.locator("#base").inputValue(), "20");
  assert.equal(await page.locator("#export").isEnabled(), false);
  assert.deepEqual(errors, []);
  await page.close();
  console.log(`Verified ${width}px pressure sizing, keyboard witness, trial and undo`);
}

(async () => {
  fs.mkdirSync("work/screens", { recursive: true });
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    for (const width of [320, 390, 768, 1440]) await inspect(browser, width);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
