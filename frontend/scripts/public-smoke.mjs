/* Run against a running public-demo build, with an installed Chromium. */
import assert from "node:assert/strict";
import puppeteer from "puppeteer-core";

const base = process.env.BASIRA_SMOKE_URL || "http://127.0.0.1:8000";
const executablePath = process.env.BASIRA_CHROME_PATH;
if (!executablePath) throw new Error("Set BASIRA_CHROME_PATH to Chromium or Chrome");
const browser = await puppeteer.launch({ executablePath, headless: true,
  args: ["--no-sandbox", "--disable-gpu"] });
const findings = [];

async function clickText(page, selector, text) {
  await page.waitForFunction((s,t) => [...document.querySelectorAll(s)].some(e => e.textContent.trim() === t), {}, selector, text);
  await page.evaluate((s,t) => [...document.querySelectorAll(s)].find(e => e.textContent.trim() === t).click(), selector, text);
}
try {
  for (const width of [1440, 390]) {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.setViewport({ width, height: 900, deviceScaleFactor: 1 });
    await page.goto(base, { waitUntil: "domcontentloaded", timeout: 120000 });
    assert.equal(await page.$('input[type="password"]'), null);
    await clickText(page, "button", "جرب بصيرة");
    await page.waitForSelector(".dashboard", { timeout: 60000 });
    assert.equal(await page.$('input[type="file"]'), null);
    assert.equal(await page.$$eval(".workspace-nav a", links => links.length), 3);
    await clickText(page, "button", "عرض التوقعات");
    await page.waitForSelector("#decision-center .decision-card", { timeout: 60000 });
    const cards = await page.$$(".decision-card");
    assert.ok(cards.length >= 2);
    assert.ok(await page.$("#predict-forecast") && await page.$("#predict-stock"));
    await page.select(".decision-filter select", "high");
    assert.ok(await page.$$eval(".decision-card", els => els.every(card => card.classList.contains("decision-high"))));
    await page.select(".decision-filter select", "all");
    await page.click(".decision-card-footer button");
    assert.equal(await page.$eval("#decision-progress", el => el.value), 1);
    await page.click(".decision-checkbox input");
    assert.equal(await page.$$(".decision-card").then(list => list.length), cards.length - 1);
    await page.click(".decision-checkbox input");
    await page.click(".decision-reviewed .decision-card-footer button");
    assert.equal(await page.$eval("#decision-progress", el => el.value), 0);
    await clickText(page, "button", "عرض نتائج التقييم");
    await page.waitForFunction(() => document.body.innerText.includes("22/22"));
    await clickText(page, "button", "استرجاع الأدلة");
    await page.waitForSelector(".intel-citations");
    assert.equal(await page.$eval("html", el => el.dir), "rtl");
    const layout = await page.evaluate(() => ({
      width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth,
      localStorage: localStorage.length, sessionStorage: sessionStorage.length,
    }));
    assert.ok(layout.scrollWidth <= layout.width + 1, `horizontal page overflow at ${width}: ${layout.scrollWidth}`);
    assert.equal(layout.localStorage, 0); assert.equal(layout.sessionStorage, 0);
    const api = await page.evaluate(async () => {
      const health = await fetch("/healthz").then(r=>r.json());
      const statuses = await Promise.all([
        fetch("/private/store"), fetch("/auth/login", {method:"POST", body:"{}"}),
        fetch("/upload/insights", {method:"POST",body:""}), fetch("/ops/metrics")
      ].map(p=>p.then(r=>r.status)));
      const prediction = await fetch("/demo/predictive/overview").then(r=>r.json());
      return {health, statuses, sample: prediction.action_plan.synthetic, policy: prediction.action_plan.policy_version};
    });
    assert.equal(api.health.version, "2.0.0");
    assert.deepEqual(api.statuses, [403,403,403,404]);
    assert.equal(api.sample, true);
    assert.equal(api.policy, "decision-policy-v1");
    assert.deepEqual(errors, []);
    if (process.env.BASIRA_SCREENSHOT_PREFIX) {
      await page.$eval("#decision-center", el => el.scrollIntoView({block:"start"}));
      await page.screenshot({ path: `${process.env.BASIRA_SCREENSHOT_PREFIX}-${width}.png` });
    }
    findings.push({width, decisions: cards.length, layout, api, errors});
    await page.close();
  }
  console.log(JSON.stringify(findings, null, 2));
} finally {
  await browser.close();
}
