import puppeteer from "puppeteer-core";

const workbook = process.env.STOREPILOT_TEST_WORKBOOK;
const frontendUrl =
  process.env.STOREPILOT_FRONTEND_URL || "http://127.0.0.1:5173";
if (!workbook) {
  throw new Error("STOREPILOT_TEST_WORKBOOK is required");
}

const browser = await puppeteer.launch({
  executablePath:
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
  args: ["--no-sandbox", "--disable-gpu"],
});

const page = await browser.newPage();
const consoleErrors = [];
const failedRequests = [];
let chatStatus = null;

page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});
page.on("requestfailed", (request) => {
  failedRequests.push(
    `${request.method()} ${request.url()}: ${request.failure()?.errorText}`,
  );
});
page.on("response", (response) => {
  if (response.url().endsWith("/upload/ask")) {
    chatStatus = response.status();
  }
});

try {
  await page.goto(frontendUrl, {
    waitUntil: "networkidle0",
  });
  await page.type('input[type="email"]', "test@example.com");
  await page.type('input[type="password"]', "local-test");
  await page.click('button[type="submit"]');
  await page.waitForSelector('input[type="file"]');

  const fileInput = await page.$('input[type="file"]');
  await fileInput.uploadFile(workbook);
  await page.type("textarea", "لخص أداء المتجر.");
  await page.click('button[type="submit"]');
  await page.waitForFunction(
    () => document.body.innerText.includes("ملخص أداء المتجر"),
    { timeout: 15000 },
  );

  const bodyText = await page.evaluate(() => document.body.innerText);
  const whiteScreen = bodyText.trim().length === 0;
  const rawObject = bodyText.includes("[object Object]");
  const errorFallback = bodyText.includes(
    "حدث خطأ أثناء عرض النتيجة",
  );

  console.log(
    JSON.stringify(
      {
        chatStatus,
        whiteScreen,
        rawObject,
        errorFallback,
        summaryVisible: bodyText.includes("ملخص أداء المتجر"),
        completionVisible: bodyText.includes("50%"),
        consoleErrors,
        failedRequests,
      },
      null,
      2,
    ),
  );

  if (
    chatStatus !== 200 ||
    whiteScreen ||
    rawObject ||
    errorFallback ||
    consoleErrors.length ||
    failedRequests.length
  ) {
    process.exitCode = 1;
  }
} finally {
  await browser.close();
}
